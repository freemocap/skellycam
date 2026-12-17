# 48PY — Choices of the server contract lane: export types, a recorded fixture, the adjusting text and count

**Status:** absorbed into [`specs/preview-4b.md#54-the-tile-for-each-camera`](../../specs/preview-4b.md#54-the-tile-for-each-camera), [`specs/preview-4b.md#55-text-messages-in-the-provider`](../../specs/preview-4b.md#55-text-messages-in-the-provider), [`specs/preview-4b.md#510-the-server-contract`](../../specs/preview-4b.md#510-the-server-contract), 2026-12-16 (commit to dom/review-entries; was accepted, 2026-12-16 (user, CR27); was proposed, 2026-12-15 (lane `contract`, finding 3 of the native-jpeg code review)).

## Decision

1. The run-time models and dicts of the server do not change. `CameraState`, `CameraGroupState` and the router models
   keep their fields, their types and their modules. The JSON of each message and `/openapi.json` keep each byte.
2. The camera states are one `Literal`: `type CameraStateName = Literal[...]` in `camera_status.py`, and
   `STATES = get_args(...)`, in the order of the shared-memory index. Only `CameraStatus.set_state` and the property
   `CameraStatus.state` have the annotation, so beartype refuses an unknown state at each write.
3. A set of states that the code writes in two or more places with the same meaning gets a name in
   `camera_status.py`: `FAILED_STATES`, `NO_CHANGE_STATES` and `SEARCHABLE_STATES`. A set that is used once stays where
   it is.
4. The shapes of the JSON messages are `TypedDict` types with `extra="forbid"` in
   `skellycam/api/server_contract.py`. They are types for the export and for the tests only: no run-time model or
   function annotation uses them. The module exports one JSON Schema, `skellycam-ui/src/services/server/server-contract.schema.json`.
5. The UI gets the types-only file `server-contract.ts`, generated from that schema by `json-schema-to-typescript`
   `16.0.0` with the options of one shared file. Both files have LF line ends.
6. `src/player/` keeps its own types (FreeMoCap copies it one way). The zod schema of the stop response stays. A
   compile-time test checks that each of them equals the generated type.
7. In the state `adjusting`, the tile shows no state text, also while the pause is on: the search box "Auto setting
   exposure..." in the middle of the tile is its one text (CR20 of the user, 2026-12-16, [ADR-QT64](QT64-choices-of-the-stop-answer-lane.md)). The player keeps
   its default text "Setting exposure…" for `adjusting`.
8. A camera in `adjusting` is in `connectedCameraIds`, so it counts as connected for each of its nine users (CR14 of
   the user, 2026-12-15). It replaced a separate list `streamingCameraIds` for the "N Streaming" count only.
9. The UI takes `CameraFailure`, `GroupWarning` and the state names from `server-contract.ts`, and checks each list of
   states with `satisfies CameraStateName[]`. `store/slices/connection/connection-types.ts` aliases the generated
   types of `app_state`. A function that reads a few fields keeps its own narrow parameter type.
10. The export marks each field of a run-time model as required, because no route excludes a field. The alias showed
   three UI types that did not match the server: `CameraConfig` fields optional, `auto` of a control never null, and
   `take_error` never null. The UI types now accept the server values. The one run-time change is
   `take_error ?? ''` in `ended-take.ts`: a null `take_error` gave a TypeError in `labelText` while the recording panel
   rendered, and now the error line shows only the camera label.

## Reason

- The bug came from TypeScript copies of server shapes that drifted from Python (the eight-state lists). A generated
  file and type tests close that path. A run-time model change closes nothing more here: the repository runs no Python
  type checker, and beartype checks a `TypedDict` only as a dict.
- A typed field in a run-time pydantic model changes `/openapi.json` (FreeMoCap commits that schema), can drop a key
  that the type does not list, can change an int to a float in JSON mode, and can give a serializer warning at each
  state tick (contract-review findings B2, M2, with probes).
- A `Literal` keeps each comparison `state == "ready"` as it is, and the stored value stays the same string. A
  `StrEnum` adds a guard only where each comparison changes.
- `adjusting`: the camera streams during its search. The user approved a tile text (CR5) and later kept only the
  search box (CR20), and approved the change of each user of `connectedCameraIds` (CR14), so one list holds one fact.

## Consequences

- A change of a message on purpose needs a new run of `write_server_messages_fixture.py` and of the export, and
  then `server-contract.ts` again.
- A subset list of states in the UI (not "streaming") can still miss a new state: tsc refuses only a wrong name there.
- A change of a router model, of its docs or of `CameraConfig` in another lane changes `/openapi.json` in the fixture.
  T-PRV-74 then fails until that lane runs the tool again.

## Evidence

Scratch probes with pydantic 2.14.3, beartype 0.23.1, TypeScript 7.0.2 and `json-schema-to-typescript` 16.0.0: a
validated `TypedDict` changes the key order; a closed one drops undeclared keys also under `SkipValidation`; a PEP 695
alias of a `Literal` becomes a named schema type; `json2ts` 16 reads a tuple only as draft-07 `items` and makes a second type for a `$ref` with a key beside it; its CLI writes
CRLF on Windows and its `compile()` gives LF; tsc refuses a missing state of a `Record`, a kind that the union does not
hold, and an eight-state player union.

## Alternatives rejected

- A separate list `streamingCameraIds` for the "N Streaming" count only (the limit before CR14): two lists for one
  fact.
- "Paused" for `adjusting` while the pause is on: the search box is the one text of `adjusting` (CR20).
- The router models moved into core: more diff in files that other lanes change, for no gain.
