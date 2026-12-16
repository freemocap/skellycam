"""The camera names of specs/certify.md 9.4 (Q628, Q1197): the four rules, the filter of 11 steps, the list of known
cameras, the record key of a camera with no USB id, and a run that gives no private text to any output (T-CERT-94,
T-CERT-100, T-CERT-127, T-CERT-216).

Each test gives its own made-up user name and host name in `private_terms`; no test reads the names of the machine.
The firmware product text is a fake: the seam `identity.firmware_text`. No test opens or lists a real camera.
"""

import json
from types import SimpleNamespace

import pytest

from skellycam.tests.capture.capture_session import capture_app
from skellycam.tests.certify.report_rules import camera_items, assert_valid, markdown_problems
from skellycam.tests.certify.test_certify import CATALOG, IDENTITY, RUN, good, paths, product, run_with

USER, HOST = "someone", "box-42"  # placeholders, not the names of a machine
TERMS = (USER, HOST)
KEY = "1234:5678"  # a USB id that is not in the list of known cameras
REFUSED = f"Camera {KEY}"


def device(name="Display name", vendor=0x1234, product_id=0x5678, firmware=None, path="fake-path"):
    return SimpleNamespace(name=name, vendor_id=vendor, product_id=product_id, path=path, virtual=False,
                           firmware=firmware)


@pytest.fixture
def firmware(monkeypatch):
    """The firmware product text of each fake device is its field `firmware` (None: the text cannot be read)."""
    monkeypatch.setattr(product(IDENTITY), "firmware_text", lambda d: d.firmware)


def name_of(text, terms=TERMS, vendor=0x1234, product_id=0x5678, display="Display name"):
    return product(IDENTITY).camera_name(device(display, vendor, product_id, text), terms)


# ---------------------------------------------------------------------------
# T-CERT-94: the rules and the filter of 9.4
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(("text", "expected"), [
    ("Caméra HD Pro", "Caméra HD Pro"),
    ("Kamera von Jürgen", "Kamera von Jürgen"),  # a name of a person passes (limit of 9.4)
    ("Bob's Webcam", "Webcam"),
    ("HD Webcam SN12AB34CD56", "HD Webcam"),
    ("Logitech® C920", "Logitech C920"),
    ("Primacam", "Primacam"),
    ("网络摄像头 HD", "网络摄像头 HD"),
    ("Веб-камера Logi", "Веб-камера Logi"),
    ("كاميرا ويب", "كاميرا ويب"),
    ("वेबकैम", "वेबकैम"),
    ("Came\u0301ra", "Caméra"),
    ("Web\u202ecam HD", "Web cam HD"),  # rule 16 of C 6: a space for a direction control [U Q1428]
    ("Web\u200bcam", REFUSED),  # U+200B is Cf, not a direction control
    ("Logit\u0435ch", REFUSED),  # a Cyrillic letter in a Latin word
    ("Cam <x>", REFUSED),
    ("See https://x", REFUSED),
    ("www.cam.example", REFUSED),
    ("Cam 192.0.2.7", REFUSED),
    ("Cam 00-1A-2B-3C-4D-5E", REFUSED),
    ("Webcam.jpg", REFUSED),
])
def test_t_cert_94_the_filter(firmware, text, expected):
    """T-CERT-94, 9.4: the filter of a firmware text of a USB id that is not in the list."""
    assert name_of(text) == expected


def test_t_cert_94_the_cut_never_falls_between_a_base_and_its_mark(firmware):
    """T-CERT-94, filter step 7: 70 letters with a mark at code point 60; the cut moves back before its base."""
    text = "x" * 60 + "\u0301" + "x" * 9  # x with an acute accent has no composed form, so NFKC keeps the mark
    assert len(text) == 70
    assert name_of(text) == "x" * 59


def test_t_cert_94_the_user_name_and_the_host_name(firmware):
    """T-CERT-94, filter step 10: a name of 3 code points or more anywhere; of 1 or 2 only as a whole word."""
    assert name_of("Webcam 李明 HD", terms=("李明",)) == REFUSED
    assert name_of("HD Camera A1", terms=("a",)) == "HD Camera A1"
    assert name_of("Camera a", terms=("a",)) == REFUSED
    assert name_of("Webcambox-42x") == REFUSED  # the host name inside a word
    # limit of 9.4: a name of 2 code points inside a run of a script with no spaces is not a whole word
    assert name_of("李明的摄像头", terms=("李明",)) == "李明的摄像头"


@pytest.mark.parametrize(("text", "expected"), [
    ("Annas-iPhone", "iPhone used as camera"),
    ("iPhone15", "iPhone used as camera"),
    ("ｉＰｈｏｎｅ", "iPhone used as camera"),
    ("iPad von Jürgen", "iPad used as camera"),
    ("FaceTime HD Camera", "Mac built-in camera"),
    ("iMac Kamera", "Mac built-in camera"),
    ("Continuity Camera", "iPhone used as camera"),
    ("Anna's Mac", "Mac built-in camera"),  # `Mac`: an example word of rule 16 of C 6 [ADR-SPZ0]
    ("Mac Camera", "Mac built-in camera"),
])
def test_t_cert_94_the_apple_words_give_a_fixed_class(firmware, text, expected):
    """T-CERT-94, rule 2: an Apple word as a whole word of the firmware text gives the class; the text is never
    copied."""
    assert name_of(text, vendor=0x05AC, product_id=0x1234) == expected


def test_t_cert_94_rules_1_3_and_4(firmware):
    """T-CERT-94, rules 1, 3 and 4: no USB id; a listed USB id; a shared generic id; a text that cannot be read. The
    display name of the OS is never the name."""
    camera_name = product(IDENTITY).camera_name
    assert camera_name(device("李明的 iPhone", None, None, "李明的 iPhone"), TERMS) == "Camera (no USB id)"
    assert camera_name(device("Kamera von someone", 0x046D, 0x085C, "USB Camera"), TERMS) == "Logitech C922"
    assert camera_name(device("Kamera von Alex", 0x4C4A, 0x4A55, "USB Camera"), TERMS) == "USB Camera"
    assert camera_name(device("Kamera von Alex", 0x4C4A, 0x4A55, None), TERMS) == "Camera 4c4a:4a55"
    # rule 1 before rule 2, the order of rule 16 of C 6 [U Q1428]: the list name, a fixed text, wins
    assert camera_name(device("Display name", 0x046D, 0x085C, "Annas-iPhone"), TERMS) == "Logitech C922"


def test_t_cert_94_each_name_obeys_the_markdown_rules(firmware):
    """T-CERT-94 (T-CERT-70 before): no name holds a character of the rules 17 and 20 of the contract."""
    for text in ("Cam <x>", "See https://x", "www.cam.example", "Cam 192.0.2.7", "a](b", "a]:b", "Cam > x"):
        assert not markdown_problems(name_of(text)), text


# ---------------------------------------------------------------------------
# T-CERT-216: the forms of the audit of 2026-12-04 in a firmware text
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("text", [
    r"C:\Users\user\cam",  # a user folder of Windows
    "/home/user/cam",  # Linux
    "/Users/user/cam",  # macOS
    "~/cam",
    r"\\?\usb#vid_046d&pid_085c#7&abc&0&0000#{65e8773d-8f56-11d0-a3b9-00a0c9223196}",
    "someone.else@example.com",
    "Cam mail someone.else@example.com now",
    "take.mp4",
    "cam.MKV",
    "PCIROOT(0)#PCI(1400)#USBROOT(0)#USB(2)",
    "Cam 00:1A:2B:3C:4D:5E",
    r"USB\VID_046D&PID_085C\ABC12345",
    r"USB\VID_046D&PID_085C\5&2A3B",
    "/dev/video0",
    "/Volumes/Disk/x",
    "/mnt/c/users/user/x",
    "Cam 192.0.2.7",
    "photo\u202egpj.mp4",  # a direction control does not hide a media extension
])
def test_t_cert_216_a_path_an_address_or_a_device_id_is_refused(firmware, text):
    """T-CERT-216, filter step 8: each of these forms gives `Camera vvvv:pppp`; nothing is removed to pass."""
    assert name_of(text, terms=("nobody-here",)) == REFUSED


@pytest.mark.parametrize("text", [
    "someoneCam", "someone-Cam", "Cam_someone", "SOMEONE cam", "Cam (SOMEONE)", "ｓｏｍｅｏｎｅ Cam",
    "box-42-cam", "Cam (BOX-42)", "Camera BOX-42",
])
def test_t_cert_216_the_user_name_and_the_host_name_in_any_form(firmware, text):
    """T-CERT-216, filter step 10: inside a longer word, with separators, in another case and in an NFKC form."""
    assert name_of(text) == REFUSED


def test_t_cert_216_case_folding_and_nfkc_of_the_terms(firmware):
    """T-CERT-216, filter step 10: both sides get NFKC and case folding."""
    assert name_of("STRASSE-Cam", terms=("Straße",)) == REFUSED
    assert name_of("Cam JÜRGEN", terms=("jürgen",)) == REFUSED
    assert name_of("Cam someone", terms=("ｓｏｍｅｏｎｅ",)) == REFUSED


def test_t_cert_216_direction_controls_and_mixed_scripts(firmware):
    """T-CERT-216, filter steps 2 and 9."""
    assert name_of("Web\u2066cam\u2069 HD") == "Web cam HD"  # a space for each, as rule 16 of C 6 [U Q1428]
    assert name_of("\u200fCam\u200e") == "Cam"
    assert name_of("some\u202eone Cam") == REFUSED  # the user name test reads the text with the controls removed
    assert name_of("Cam box\u2066-42") == REFUSED
    assert name_of("R\u0430zer Cam") == REFUSED  # a Cyrillic a
    assert name_of("Cam\tHD") == REFUSED  # Cc


def test_t_cert_216_what_the_filter_cannot_do(firmware):
    """T-CERT-216, the limits of 9.4: a serial under 8 characters or with a separator, and a name of a person who is
    not the user of the run, pass. Only the person who sends the report sees them there (9.4)."""
    assert name_of("Cam SN 1A2B3C") == "Cam SN 1A2B3C"
    assert name_of("Cam SN 1234-5678") == "Cam SN 1234-5678"
    assert name_of("Anna Beispiel Webcam", terms=("abeispiel", HOST)) == "Anna Beispiel Webcam"


LONG = " HD Pro Webcam C920 with dual stereo microphones and autofocus lens"


@pytest.mark.parametrize(("text", "terms", "expected"), [
    ("Anna'‮s Webcam", TERMS, REFUSED),  # step 5 removes "Anna's " from one form only
    ("Bob’⁧s⁩ Webcam", TERMS, REFUSED),
    ("Bob'‎s Webcam", TERMS, REFUSED),
    ("Cam SN12‮345678", TERMS, REFUSED),  # step 6 removes the serial from one form only
    ("Cam (SN‮AB12CD34)", TERMS, REFUSED),
    ("а‮nna Cam", ("anna",), REFUSED),  # step 9 refuses a form
    ("Logi‮тех Cam", (), REFUSED),
    ("Annas i‮Phone", TERMS, "iPhone used as camera"),  # rule 2 reads both forms before the filter
    ("Web‮cam HD", TERMS, "Web cam HD"),  # the forms differ only in spaces: the form of rule 16 of C 6
    ("Anna'‮s" + LONG, TERMS, REFUSED),  # the cut of step 7 does not hide a difference
    ("Anna’‮s" + LONG, TERMS, REFUSED),
    ("Anna'‮s " + "a‮" * 40, TERMS, REFUSED),
    ("Bartholomew's‮Cam SN12‮345678", TERMS, REFUSED),  # step 5 in one form, step 6 in the other
    ("Anna's‮Webcam 1234‮5678", TERMS, REFUSED),
])
def test_t_cert_216_a_direction_control_that_changes_a_step_is_refused(firmware, text, terms, expected):
    """T-CERT-216, 9.4 filter step 2 [U Q1463]: steps 3 to 6 run on both forms of the text (the controls as spaces,
    and the controls removed). When the two results differ in more than spaces, before the cut of step 7, the name
    is `Camera vvvv:pppp`. A refusal of either form refuses. Rule 2 reads both forms."""
    assert name_of(text, terms=terms) == expected


@pytest.mark.parametrize("apostrophe", ["'", "\u2019", "\u02bc"])
def test_t_cert_216_a_possessive_with_each_apostrophe(firmware, apostrophe):
    """T-CERT-216, filter step 5 [ADR-51AH, awaiting the owner]: U+2019 and U+02BC count as `'`."""
    assert name_of(f"Anna{apostrophe}s Webcam") == "Webcam"


@pytest.mark.parametrize("mark", ["\ufe0f", "\ufe00", "\U000e0100", "\u034f", "\u180b", "\u17b4", "\u115f",
                                  "\u3164", "\uffa0"])
def test_t_cert_216_a_default_ignorable_code_point_is_refused(firmware, mark):
    """T-CERT-216, filter step 2 [ADR-51AH, awaiting the owner]: a Default_Ignorable code point that step 2 does not
    remove (a variation selector, CGJ, a Mongolian selector, a Khmer inherent vowel, a Hangul filler) is refused, so
    `some<VS16>one` cannot show the user name and pass."""
    assert name_of(f"some{mark}one Cam") == REFUSED
    assert name_of(f"HD{mark} Cam", terms=()) == REFUSED


def test_t_cert_216_steps_6_7_8_and_11(firmware):
    """T-CERT-216: the brackets that step 6 empties go; the cut of step 7 leaves no space at the end; the PCI pattern of
    step 8; step 11 on a text that becomes empty."""
    assert name_of("HD Webcam (SN12AB34CD56)") == "HD Webcam"
    assert name_of("x" * 59 + " " + "y" * 20) == "x" * 59
    assert name_of("Cam 0000:00:14.0") == REFUSED
    assert name_of("Cam 00:14.0") == REFUSED
    assert name_of("SN12AB34CD56") == REFUSED
    assert name_of("!!! ###") == REFUSED


def test_t_cert_216_the_list_comes_before_the_class(firmware, monkeypatch):
    """T-CERT-216, 9.4 [U Q1428]: rule 1 (the list) before rule 2 (the class), the order of rule 16 of C 6, also in the
    OpenCV block. In the OpenCV block rule 2 reads the firmware text and the name of the detection, for each camera
    that is not in the list, with or without a USB id: `kind` `phone` from an Apple word in the firmware text only,
    and from one in the detection name only of a camera with no USB id (rule 2 before rule 4)."""
    assert name_of("FaceTime HD Camera", vendor=0x046D, product_id=0x085C) == "Logitech C922"
    units = product(CATALOG).opencv_units([device("USB Video Device", 0x05AC, 0x1234, "iPhone"),
                                           device("Example's iPhone", None, None, None, path="p2"),
                                           device("Example's iPhone", 0x046D, 0x085C, None, path="p3")], TERMS)
    assert [(u["name"], u["kind"]) for u in units] == [("iPhone used as camera", "phone"),
                                                       ("iPhone used as camera", "phone"), ("Logitech C922", "rate")]


@pytest.mark.parametrize("text", ["{not json", "[]", '{"format": 1}', '{"format": 1, "cameras": []}',
                                  '{"format": 1, "cameras": {"046d:085c": "Logitech C922"}}',
                                  '{"format": 1, "cameras": {"046d:085c": {"name": 3}}}'])
def test_t_cert_100_a_bad_or_missing_list_gives_no_list(tmp_path, monkeypatch, caplog, text):
    """T-CERT-100 [ADR-51AH]: a damaged or wrongly formed list gives no list and one log line with no path."""
    identity = product(IDENTITY)
    path = tmp_path / "list" / "known_cameras.json"
    path.parent.mkdir()
    path.write_text(text, encoding="utf-8")
    monkeypatch.setattr(identity, "KNOWN_CAMERAS", path)
    identity.known_cameras.cache_clear()
    try:
        with caplog.at_level("INFO", logger=identity.__name__):
            assert identity.known_cameras() == {}
            assert identity.known_cameras() == {}
        lines = [r.getMessage() for r in caplog.records if r.name == identity.__name__]
        assert len(lines) == 1 and str(tmp_path) not in lines[0] and "list" in lines[0], lines
    finally:
        identity.known_cameras.cache_clear()


def test_t_cert_100_a_missing_list(tmp_path, monkeypatch, caplog, firmware):
    """T-CERT-100 [ADR-51AH]: no file gives no list, one log line with no path, and the firmware name."""
    identity = product(IDENTITY)
    monkeypatch.setattr(identity, "KNOWN_CAMERAS", tmp_path / "no-such-folder" / "known_cameras.json")
    identity.known_cameras.cache_clear()
    try:
        with caplog.at_level("INFO", logger=identity.__name__):
            assert name_of("USB Camera", vendor=0x046D, product_id=0x085C) == "USB Camera"
        lines = [r.getMessage() for r in caplog.records if r.name == identity.__name__]
        assert len(lines) == 1 and str(tmp_path) not in lines[0] and "no-such-folder" not in lines[0], lines
    finally:
        identity.known_cameras.cache_clear()


# ---------------------------------------------------------------------------
# T-CERT-100: the list of known cameras
# ---------------------------------------------------------------------------

KEY_FORM = r"[0-9a-f]{4}:[0-9a-f]{4}"


def list_problems(data) -> list:
    """The rules of 9.4 for `known_cameras.json`: format 1; each key a USB id in lower-case hex, or the USB id, `|` and
    a product text that a model can have (its own filtered form, with no personal-device word); a name of at most 60
    characters that the filter keeps; `usb3_capable` absent or a bool; no entry for the generic id `4c4a:4a55` alone."""
    import re
    identity = product(IDENTITY)
    camera_name = identity.name_filter
    out = [] if data.get("format") == 1 else ["format"]
    for key, entry in data.get("cameras", {}).items():
        name = entry.get("name")
        ids, bar, text = key.partition("|")
        if not re.fullmatch(KEY_FORM, ids) or key == "4c4a:4a55" or bar and (
                camera_name(text, ids, ()) != text or identity.apple_class(text)):
            out.append(f"{key}: key")
        if not isinstance(name, str) or len(name) > 60 or camera_name(name, ids, ()) != name:
            out.append(f"{key}: name")
        if "usb3_capable" in entry and not isinstance(entry["usb3_capable"], bool):
            out.append(f"{key}: usb3_capable")
    return out


def test_t_cert_100_the_list_of_known_cameras():
    """T-CERT-100, 9.4: the shipped file has the three entries of 9.4 and no `4c4a:4a55`; the checker takes a key
    with a product text and refuses each bad entry."""
    identity = product(IDENTITY)
    data = json.loads(identity.KNOWN_CAMERAS.read_text(encoding="utf-8"))
    assert list_problems(data) == []
    assert data["cameras"] == {"046d:085c": {"name": "Logitech C922", "usb3_capable": False},
                               "046d:0843": {"name": "Logitech C930e", "usb3_capable": False},
                               "1532:0e05": {"name": "Razer Kiyo Pro", "usb3_capable": True}}
    assert identity.known_cameras() == data["cameras"]
    for good in ("1234:5678|HD Webcam", "4c4a:4a55|USB Camera"):
        assert list_problems({"format": 1, "cameras": {good: {"name": "Maker A Webcam"}}}) == [], good
    for key in ("1234:5678|", "1234:5678|HD  Webcam", "1234:5678|HD Webcam SN12AB34CD56", "1234:5678|Cam <x>",
                "1234:5678|HD|Webcam", "1234:5678|iPhone Camera", "1234:567|HD Webcam", "1234:5678\n"):
        assert list_problems({"format": 1, "cameras": {key: {"name": "Maker A Webcam"}}}) == [f"{key}: key"], key
    for bad in ({"46d:85c": {"name": "Cam"}}, {"046d:085c": {"name": "x" * 61}}, {"046d:085c": {"name": "Cam <x>"}},
                {"046d:085c": {"name": "Cam", "usb3_capable": "yes"}}, {"4c4a:4a55": {"name": "USB Camera"}}):
        assert list_problems({"format": 1, "cameras": bad}), bad


# ---------------------------------------------------------------------------
# T-CERT-127 and T-CERT-216: a run gives no private text to any output
# ---------------------------------------------------------------------------

# (vendor, product, display name of the OS, firmware text); each display name and each firmware text holds the user
# name or the host name
CAMERAS = ((0x046D, 0x085C, "Kamera von someone", "USB Camera box-42"),
           (0x1234, 0x5678, r"C:\Users\user\cam someone.else@example.com", "someone's HD Webcam SN12AB34CD56"),
           (None, None, "someone's iPhone", "iPhone of box-42"),
           (None, None, "李明的摄像头", None))  # T-CERT-127: a raw name in CJK
NAMES = ["Logitech C922", "Camera 1234:5678", "Camera (no USB id)", "Camera (no USB id)"]


def private_devices(infos):
    return [d.model_copy(update=dict(vendor_id=v, product_id=p, name=name))
            for d, (v, p, name, _) in zip(infos, CAMERAS)]


def leaks(value) -> list:
    """Each private text that the serialized value holds, case folded."""
    text = json.dumps(value, ensure_ascii=False).casefold()
    words = [USER, HOST, "example.com", "users", "iphone", "kamera"] + [c[2].casefold() for c in CAMERAS]
    return [w for w in words if w in text]


def test_t_cert_127_and_216_a_run_gives_no_private_text_to_any_output(monkeypatch, tmp_path):
    """T-CERT-127, T-CERT-216, 9.4: a quick run and its plan with four cameras whose display names and firmware texts
    hold the user name or the host name. No summary name, `module`, cleanup row, notice, plan item or progress message
    holds any of them; the names follow 9.4; the record keys a camera with no USB id by its raw display name."""
    firmware = {}
    monkeypatch.setattr(product(IDENTITY), "firmware_text", lambda d: firmware.get(d.path))
    messages = []
    with capture_app(monkeypatch, [good(), good(), good(), good()]) as app:
        devices = private_devices(app.factory.device_infos())
        firmware.update({d.path: c[3] for d, c in zip(devices, CAMERAS)})
        report = run_with(app, tmp_path, devices=devices, private_terms=TERMS,
                          progress=lambda m: messages.append(json.loads(json.dumps(m))))
    assert_valid(report)
    plan = product(RUN).plan("quick", devices=devices, private_terms=TERMS,
                             **{k: v for k, v in paths(tmp_path).items() if k != "recording_folder"})
    assert [c["name"] for c in plan["details"]["cameras"]] == NAMES
    assert [i["name"] for i in camera_items(report)] == ["Logitech C922", "Camera 1234:5678", "Camera (no USB id)"]
    modules = {c["module"] for c in report["checks"] + report.get("cleanup", []) if c.get("module")}
    assert modules <= set(NAMES), modules
    for value in (report, plan, messages):
        assert leaks(value) == [], leaks(value)
    record = json.loads((tmp_path / "camera_checks.json").read_text(encoding="utf-8"))["rows"]
    devices_of_rows = sorted(r["device"] for r in record)
    # 2.5: one row for each raw display name of a camera with no USB id; never `Camera (no USB id)`
    assert devices_of_rows == ["046d:085c", "1234:5678", "nousb:someone's iPhone", "nousb:李明的摄像头"], (
        devices_of_rows)


def test_t_cert_216_the_opencv_block_gives_no_private_text(tmp_path, monkeypatch):
    """T-CERT-216, 9.4, 10.8: the plan of the OpenCV block with the same cameras. `details.cameras` of the native
    path is empty, and the block names follow 9.4 with rule 2 before rule 1 on the detection name."""
    from skellycam.tests.certify.test_certify_opencv_rate import c922_like, fakes

    monkeypatch.setattr(product(IDENTITY), "system_backend", lambda: "v4l2")
    firmware = {}
    monkeypatch.setattr(product(IDENTITY), "firmware_text", lambda d: firmware.get(d.path))
    factory = fakes(*(c922_like() for _ in CAMERAS))
    devices = private_devices(factory.device_infos())
    firmware.update({d.path: c[3] for d, c in zip(devices, CAMERAS)})
    units = product(CATALOG).opencv_units(devices, TERMS)
    assert [u["name"] for u in units] == ["Logitech C922", "Camera 1234:5678", "iPhone used as camera",
                                          "Camera (no USB id)"]
    assert [u["kind"] for u in units] == ["rate", "rate", "phone", "rate"]
    plan = product(RUN).plan("full", devices=[], opencv=dict(devices=devices, factory=factory), private_terms=TERMS,
                             checks_path=tmp_path / "camera_checks.json", opencv_checks=True)
    assert leaks([u["name"] for u in units]) == ["iphone"]  # the fixed class text only
    assert leaks(plan) == [], leaks(plan)
