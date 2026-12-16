# 8HHG — No request outside the browser test harness

**Status:** absorbed into [`specs/player.md#121-kinds-and-runners-agent-34`](../../specs/player.md#121-kinds-and-runners-agent-34), [`specs/player.md#123-test-list`](../../specs/player.md#123-test-list), 2026-12-16 (commit to dom/absorb-entries; was accepted, 2026-12-09 (user, Q1481 of [ADR-6KDS](6KDS-decisions-of-the-user-of-2026-12-09-q1475-to-q1488.md); commit to dom/answers-q1475); was proposed, 2026-12-09 (lane `dom/harness-no-network`)).

## Decision

A browser test of `skellycam-ui/` (`npm run test:player:browser`) sends no request outside its harness. Three
guards apply. Only test code changes. `specs/player.md` 12.1 states the rule.

1. **The main process blocks.** The harness main process (`src/player/tests/harness/main.ts`) installs
   `session.defaultSession.webRequest.onBeforeRequest` before the first window. It blocks each `http`, `https`,
   `ws` and `wss` request and keeps it as `<method> <url>`. The one exception is a loopback host (`127.0.0.1`,
   `localhost`, `[::1]`) on a port that the hook `allowServerPort` registered. The hook refuses 53117. A browser
   test registers a port only through `allowServer` of `preview-kit.ts`, which takes a started `UiServer` (the
   port that `ui_server.py` bound, which the system chose), not a number. The preview bench registers the port of
   its config. Other schemes (`file`, `data`, `blob`, `skellycam-take`) reach
   no server and pass.
2. **The close of the app fails the test.** `launch()` in `src/player/tests/browser/harness.ts` wraps
   `app.close()`. Before the close, it takes the kept list from the main process, and a soft `expect` fails the
   test when the list is not empty. Then it closes the app. Every spec launches through `launch()`, so the check
   applies to each spec. A soft `expect` hides no earlier error. Because the check runs before the close, a close
   that rejects or hangs, or whose error the preview kit ignores (`limited`), still reports the list. A request
   that starts during the close is not checked. The preview bench starts Electron itself, not through `launch()`:
   at its end, `runPreviewBench` takes the kept list and its result fails when the list is not empty.
3. **The page refuses.** Each harness page imports `src/player/tests/harness/no-network.ts` first. It replaces
   `window.fetch` at page load. The real `fetch` gets an `http` or `https` URL only for the origin that the page
   allowed (`allowServerOrigin`, the `ui_server.py` of the page `preview`). Each other one rejects with "no fake
   answer for ..." and is also kept by the main process, so the test fails also when the product swallows the
   error. `holdApplies()` and `captureApplies()` chain on this fetch, so an unhandled server URL never goes to the
   real `fetch`.
4. **No server URL.** The page `camera-list` sets the server URL of the app to `no-server.invalid:9` at load,
   with the public setters of `serverUrls`. RFC 2606 reserves `.invalid`: the name never resolves. The page
   `preview` sets its own host and port in `start()`. The pages `harness` and `host` use no server URL. No
   product code changes.
5. **The one test that sent requests.** T-REQ-108 now calls `holdApplies()` and answers each apply request with
   the fake answer (200) after each selection.
6. **Tests of the guard.** T-PLAY-107 (http: refused by the page, blocked by the main process, a test that does
   not take a blocked request fails) and T-PLAY-108 (WebSocket). They need no listener on port 53117.

## Reason

On 2026-12-09 a live server with three cameras open on port 53117 got `POST /skellycam/camera/group/apply` for
"Logitech BRIO" (cam0): three requests at one time, then three more about 10 minutes later. It refused them (409
and 422). "Logitech BRIO" is a fake name of the page `camera-list` (`NAMES`). The browser suite ran at those
times. The UI talks to `http://localhost:53117` by default (`DEFAULT_PORT` in `server-urls.ts`). Before this
change, the fake answers existed only after `holdApplies()`, and that fetch passed each other URL to the real
`fetch`. A test with no `holdApplies()` sent its request to the real port. With cameras open, such a request can
close or reconfigure the cameras or stop a recording.

## Evidence

- Code facts: `skellycam-ui/src/services/server/server-helpers/server-urls.ts` (`DEFAULT_HOST`, `DEFAULT_PORT`);
  `holdApplies()` in `src/components/camera-config-tree-view/tests/harness/camera-list/page.tsx`
  (`return real(input, init)` for each other URL).
- A run of the suite with guard 1 and the check of guard 2 only (Playwright 1.65.1, Electron 45.3.4,
  2026-12-09; nothing answered on port 53117 before the run): 117 passed, 1 failed. The one failure was T-REQ-108
  (`camera-list-review.spec.ts`) with three blocked `POST http://localhost:53117/skellycam/camera/group/apply`.
  A selection in the drop-downs of the settings box of camera 0 sends an apply request, and the test did not call
  `holdApplies()`. This gives three requests at one time for each run, as the live server saw. No other test sent
  a request outside its harness: no detect, close-all, record or WebSocket request to port 53117, no other host,
  and no request from the pages `harness`, `host` and `preview` (the page `preview` reached only its own
  `ui_server.py`).
- The same suite after the change: 121 passed (118 and T-PLAY-107 (A), (B), T-PLAY-108); no request blocked or
  refused.

## Alternatives rejected

- `context.route` or `context.routeWebSocket` of Playwright: Playwright can install them only after
  `firstWindow()`, so the first requests of a page load are not covered. The session hook of the main process
  covers each request from the start, also a WebSocket.
- A change of `DEFAULT_PORT` or of the product for test builds: a product change. The public setters of
  `serverUrls` give the same result in the harness page.
- A hard `throw` at the close: it hides the earlier error of a test.

## Not repeated

- A fake `fetch` that passes "each other URL" to the real `fetch` sends a missed request to a real server. A fake
  must refuse what it does not answer.
- The player module (`src/player/`) imports nothing outside it (T-PLAY-35). The guard of the page imports no
  product module for this reason; the page `camera-list` sets the server URL itself.
