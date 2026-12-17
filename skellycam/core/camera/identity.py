"""Camera identity (specs/certify.md 3.1, 9.4): the backend of the system, the USB id, the model and the label of a
camera, its product text and its name. The gate of unchecked models and the detection of the main process use it,
and certify uses it (ADR-CM2T). No camera, no process. The reads of the system are the firmware product text of a
camera (`firmware_text`, 9.4 rule 3), with no open of the camera, the shipped list of known cameras, and the user name
and the host name (`machine_terms`).
"""

import functools
import getpass
import hashlib
import json
import logging
import platform
import re
import socket
import unicodedata
from pathlib import Path

from skellycam.core.device_detection import usb_connection

logger = logging.getLogger(__name__)

BACKENDS = {"Windows": "media-foundation", "Linux": "v4l2", "Darwin": "avfoundation"}
# 9.4 rule 2: the personal-device words, tested in this order, and their class texts (rule 16 of C 6)
APPLE_CLASSES = (("ipad", "iPad used as camera"), ("iphone", "iPhone used as camera"),
                 ("continuity", "iPhone used as camera"), ("macbook", "Mac built-in camera"),
                 ("imac", "Mac built-in camera"), ("mac", "Mac built-in camera"), ("facetime", "Mac built-in camera"))


def system_backend() -> str:
    return BACKENDS.get(platform.system(), "v4l2")


def device_key(device) -> str | None:
    """`vvvv:pppp`, or None with no USB ids (3.4)."""
    if device.vendor_id is None or device.product_id is None:
        return None
    return f"{device.vendor_id:04x}:{device.product_id:04x}"


def product_mark(product: str | None) -> str:
    """3.1 [skellyspecs ADR-ABF7]: `-<h>`, the first 6 hex digits of the SHA-256 of the UTF-8 of the product text,
    or "" for `null`. Six hex digits with a hyphen before them are not a serial number by rule 6 of C 6."""
    return f"-{hashlib.sha256(product.encode('utf-8')).hexdigest()[:6]}" if product else ""


def model_name(backend: str, vendor_id: int | None, product_id: int | None, product: str | None = None) -> str:
    """`cam.<backend>.<vid>-<pid>[-<h>]` (3.1): `<h>` marks the product text of the model [skellyspecs ADR-ABF7]."""
    ids = "nousb-nousb" if vendor_id is None or product_id is None else f"{vendor_id:04x}-{product_id:04x}"
    return f"cam.{backend}.{ids}{product_mark(product) if vendor_id is not None and product_id is not None else ''}"


def label(backend: str, vendor_id: int | None, product_id: int | None, n: int, product: str | None = None) -> str:
    return f"{model_name(backend, vendor_id, product_id, product)}.{n}"


def model_of(label_: str) -> str:
    """The model part of a camera label: the label with no `.<n>` (3.1)."""
    return label_.rsplit(".", 1)[0]


def camera_units(devices, backend: str, private_terms, product_of=None) -> list:
    """(label, device, product) of each real camera, `<n>` for each model in the detection order (3.1). The model is
    the USB id and the product text (`model_product`) [skellyspecs ADR-ABF7]. `product_of(device)`: the product text
    that a detection kept, so that no firmware is read (host-api.md 6b)."""
    out, counts = [], {}
    for device in devices:
        if device.virtual:
            continue
        product = product_of(device) if product_of is not None else model_product(device, private_terms)
        model = model_name(backend, device.vendor_id, device.product_id, product)
        out.append((f"{model}.{counts.get(model, 0)}", device, product))
        counts[model] = counts.get(model, 0) + 1
    return out


def apple_class(name: str | None) -> str | None:
    """9.4 rule 2: the class text of a name with an Apple device word as a whole word (a run of letters or a run of
    digits, after NFKC and case folding), else None."""
    folded = unicodedata.normalize("NFKC", name or "").casefold()
    # both forms of step 2: a direction control splits a word, and with the control removed the word is whole
    words = {word for form in (folded, folded.translate(_DIRECTION)) for word in re.findall(r"[^\W\d_]+|\d+", form)}
    return next((text for word, text in APPLE_CLASSES if word in words), None)


# ----- camera names (9.4) -----

NO_USB_ID = "Camera (no USB id)"  # rule 4
KNOWN_CAMERAS = Path(__file__).resolve().parent / "known_cameras.json"  # rule 1
_DIRECTION = dict.fromkeys((0x200E, 0x200F, *range(0x202A, 0x202F), *range(0x2066, 0x206A)))  # filter step 2
# step 2 [U Q1203]: Default_Ignorable_Code_Point of DerivedCoreProperties.txt, Unicode 15.1 (the version of
# `unicodedata` of Python 3.13); the standard library has no such property. A text that holds one after the removal
# of the direction controls is refused: most are Cf or Cn and step 2 refuses them already; this adds the variation
# selectors, CGJ, the Mongolian selectors, the Khmer inherent vowels and the Hangul fillers.
_IGNORABLE = ((0x00AD, 0x00AD), (0x034F, 0x034F), (0x061C, 0x061C), (0x115F, 0x1160), (0x17B4, 0x17B5),
              (0x180B, 0x180F), (0x200B, 0x200F), (0x202A, 0x202E), (0x2060, 0x206F), (0x3164, 0x3164),
              (0xFE00, 0xFE0F), (0xFEFF, 0xFEFF), (0xFFA0, 0xFFA0), (0xFFF0, 0xFFF8), (0x1BCA0, 0x1BCA3),
              (0x1D173, 0x1D17A), (0xE0000, 0xE0FFF))
_APOSTROPHES = {0x2019: "'", 0x02BC: "'"}  # step 5 [U Q1202 for U+2019; U+02BC: ADR-51AH]
_SIGNS = set(" .,:;_+=()'%/?·-")  # step 3: the set that the relay keeps (C 6 rule 18)
_REFUSED = re.compile("|".join((  # step 8: the ASCII patterns of C 6 rules 1, 3, 4, 5, 7, 17, 20
    r"\b[A-Za-z]:[\\/]|\\\\[^\\\s]|/(?:home|Users|root)/|~[\\/]",
    r"\b(?:[0-9a-fA-F]{4}:)?[0-9a-fA-F]{2}:[0-9a-fA-F]{2}\.[0-7]\b",
    r"\b(?:[0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}\b",
    r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
    r"(?i:\.(?:jpg|jpeg|png|bmp|tif|tiff|webp|mp4|avi|mkv|mov|webm|wav|mp3|flac))$",
    r"<|\]\(|\]:|://|(?i:www\.)",
    r"\b(?:(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)\.){3}(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)\b",
    # the device paths, device instance ids and location paths that rule 1 does not catch [ADR-51AH]
    r"(?i:/(?:dev|mnt|media|volumes|users|run|tmp|var|private|proc|sys)/)",
    r"(?i:\b(?:usb|pci|hid|swd|root|acpi|usbstor)\\|\b(?:pciroot|usbroot|acpi)\(|\bvid_[0-9a-f]{4})")))


def machine_terms() -> tuple:
    """Step 10 of 9.4: the user name and the host name of this machine, the private terms of a run and of the
    detection."""
    terms = []
    for get in (getpass.getuser, socket.gethostname):
        try:
            terms.append(get())
        except Exception:  # a missing fact must not break the detection or certify
            pass
    return tuple(terms)


def known_key(key: str, product: str | None) -> str:
    """Rule 1 [skellyspecs ADR-ABF7]: the key of the shipped list for a USB id and a product text:
    `vvvv:pppp|<product>`. A filtered product text never holds `|` (step 3)."""
    return f"{key}|{product}"


def known_entry(key: str | None, product: str | None) -> dict:
    """Rule 1: the entry of the USB id and the product text, else the entry of the USB id alone, else {}."""
    if key is None:
        return {}
    cameras = known_cameras()
    return (cameras.get(known_key(key, product)) if product else None) or cameras.get(key) or {}


@functools.cache
def known_cameras() -> dict:
    """Rule 1: `{vvvv:pppp or vvvv:pppp|<product>: {name, usb3_capable}}` of the shipped list (T-CERT-100 checks the
    file). A missing, damaged or wrongly formed file gives no list, so each camera gets the name of rule 2, 3 or 4, and one log line
    with no path [ADR-51AH]."""
    try:
        cameras = json.loads(KNOWN_CAMERAS.read_text(encoding="utf-8"))["cameras"]
        if not isinstance(cameras, dict) or not all(
                isinstance(entry, dict) and isinstance(entry.get("name"), str) for entry in cameras.values()):
            raise ValueError("not the form of certify.md 9.4")
        return cameras
    except (OSError, ValueError, KeyError, TypeError) as error:  # json.JSONDecodeError is a ValueError
        logger.warning(f"certify: the list of known cameras was not read ({type(error).__name__}); no list names")
        return {}


def firmware_text(device) -> str | None:
    """Rule 3: the product text in the firmware of the camera (iProduct), read with no open; None when it cannot be
    read. The display name of the OS is never read here."""
    return usb_connection.usb_product_text(device.path)


def model_product(device, private_terms=()) -> str | None:
    """The product text of the camera model (3.1, 3.4) [skellyspecs ADR-ABF7]: the firmware text after the filter of
    9.4, or None with no USB id, for a text with an Apple word (rule 2), for a text that cannot be read and for a
    refused text."""
    key = device_key(device)
    text = firmware_text(device) if key else None
    if not text or apple_class(text):
        return None
    name = name_filter(text, key, private_terms)
    return None if name == f"Camera {key}" else name


def camera_name(device, private_terms, detection_apple=False) -> str:
    """9.4: the name of a camera in each output of a run and a plan; the first rule that applies, in the order of the
    sources of rule 16 of C 6 [U Q1428]. With `detection_apple` (the OpenCV block, 10.8) rule 2 also tests the name
    of the detection, so a phone with no USB id gets its class before rule 4. Rule 1 takes the entry of the USB id
    and the product text first [skellyspecs ADR-ABF7]."""
    key = device_key(device)
    listed = known_entry(key, model_product(device, private_terms) if key else None).get("name")
    if listed:
        return listed
    text = firmware_text(device) if key else None
    apple = apple_class(text) or (apple_class(device.name) if detection_apple else None)
    return apple or (NO_USB_ID if key is None else name_filter(text, key, private_terms))


def _words(text: str) -> list:
    """The words of steps 9 and 10: each run of letters, marks and numbers."""
    return "".join(c if unicodedata.category(c)[0] in "LMN" else " " for c in text).split()


def name_filter(text: str | None, key: str, private_terms) -> str:
    """The filter of 9.4 (steps 1 to 11) on a firmware text: the filtered text, or `Camera vvvv:pppp`. Steps 3 to 6
    run on two forms of the text: the direction controls as spaces (rule 16 of C 6) and the direction controls removed.
    When the two results differ in more than spaces, before the cut of step 7, the text is refused [U Q1463]. Else
    steps 7 to 11 run on both forms, a refusal of either form refuses, and the name is the form of rule 16."""
    refused = f"Camera {key}"
    if not text:
        return refused
    spaced = unicodedata.normalize("NFKC", text)  # 1
    raw = spaced.translate(_DIRECTION)  # 2: removed, for the refusals of steps 2, 8 and 10
    if any(unicodedata.category(c) in ("Cf", "Cc", "Co", "Cs", "Cn")
           or any(low <= ord(c) <= high for low, high in _IGNORABLE) for c in raw):  # 2
        return refused
    if _REFUSED.search(raw):  # 8: also on the text before step 3, which turns `<`, `\`, `@` and `~` into spaces
        return refused
    terms = [t for t in (unicodedata.normalize("NFKC", term or "").casefold().strip() for term in private_terms) if t]
    if any(len(term) >= 3 and term in raw.casefold() for term in terms):  # 10, on the raw string
        return refused
    cleaned = [_clean(form) for form in (spaced, raw)]  # 2: a direction control is a space, or nothing
    if "".join(cleaned[0].split()) != "".join(cleaned[1].split()):  # 2: a control changed a step [U Q1463]
        return refused
    names = [_finish(name, terms) for name in cleaned]
    return refused if None in names else names[0]


def _clean(form: str) -> str:
    """Steps 3 to 6 of 9.4 on one form of the text."""
    name = "".join(c if unicodedata.category(c)[0] in "LMN" or c in _SIGNS else " "
                   for c in form.translate(_APOSTROPHES))  # 3 (the apostrophes of step 5 first)
    name = re.sub(r"^.*?'s ", "", " ".join(name.split()), count=1)  # 4, 5
    name = re.sub(r"[^\W_]{8,}", lambda m: "" if sum(c.isdigit() for c in m[0]) >= 4 else m[0], name)  # 6
    return " ".join(re.sub(r"\(\s*\)", "", name).split())


def _finish(name: str, terms: list) -> str | None:
    """Steps 7 to 11 of 9.4 on one form of the text: the name, or None for a refusal."""
    if len(name) > 60:  # 7: the cut moves back to the start of a base character with marks
        cut = 60
        while cut and unicodedata.category(name[cut])[0] == "M":
            cut -= 1
        name = name[:cut].strip()
    if _REFUSED.search(name):  # 8
        return None
    for word in _words(name):  # 9: the script of a letter is the first word of its Unicode name
        if len({unicodedata.name(c, "").split(" ")[0] for c in word if unicodedata.category(c)[0] == "L"}) > 1:
            return None
    folded, whole = name.casefold(), _words(name.casefold())
    if any((len(term) >= 3 and term in folded) or term in whole for term in terms):  # 10
        return None
    return name or None  # 11
