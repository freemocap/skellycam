# 4P4M — Decisions of the user on the camera-name filter (Q1202 to Q1205)

**Status:** absorbed into
[`specs/certify.md#94-privacy-and-camera-names-u-a`](../../specs/certify.md#94-privacy-and-camera-names-u-a),
2026-12-04 (commit to dom/name-filter; was accepted, 2026-12-04 (user, Q1202 to Q1205; relayed by the supervisor)).

## Decision

The owner answered on 2026-12-04, in his words: "Q1202-1205 agree". Each question that he saw and its
recommendation, word for word:

1. **Q1202.** "Curly apostrophe: Does the filter treat `’` like `'`, so "Anna’s Webcam" becomes "Webcam" again?
   Today's code on the product branch already does this; the new filter lost it." Recommendation: "Yes."
2. **Q1203.** "Invisible characters: Does the filter refuse a camera name that holds an invisible Unicode character
   (for example a variation selector), giving `Camera vvvv:pppp`? Such a character lets a name display as the user
   name while it slips past the user-name check." Recommendation: "Yes."
3. **Q1204.** "Stricter refusal than the spec text: Spec 9.4 tests for private patterns only after it has replaced
   `\`, `@` and `<` by spaces, so read literally a path or an email would pass as plain words. The lane tests the raw
   text too, and also refuses device paths and Windows instance ids. Do we keep it as built?" Recommendation: "Yes."
4. **Q1205.** "First run on real cameras: After the fix round and a green re-check, do I merge the name filter, so
   the product-text read runs on your cameras at the next certify run? A record-only certify row that reports
   whether the read worked is specified in the lane and built later." Recommendation: "Yes. It is the same kind of
   access the product already makes, and until it merges camera names in reports stay unchecked."

Thus [`specs/certify.md`](../../specs/certify.md) 9.4: step 5 treats U+2019 as `'`; step 2 refuses a code point of
`Default_Ignorable_Code_Point`; step 8 also reads the text after step 2 and refuses device paths, device instance
ids and location paths. After the fix round and a green re-check, the supervisor merges `dom/name-filter`.

## Reason

The words of the recommendations above. Q1202 restores a protection of the old code. Q1203 closes the case
`some<VS16>one`, which displays as the user name. Q1204 keeps the refusal that the intent of step 8 needs.

## Consequences

The list of the ignorable code points, U+02BC in step 5 and the list of refused device forms are choices of the
lane ([ADR-51AH](51AH-choices-of-the-camera-name-filter-lane.md)). The merge of Q1205 is in
[open-work.md](../open-work.md) until it is done.
