# Z35A — Decisions of the user on the choices of the apply-at-once lane, Q1451 to Q1457

**Status:** absorbed into [`specs/camera-requests.md#18a-each-setting-applies-at-once`](../../specs/camera-requests.md#18a-each-setting-applies-at-once), 2026-12-09 (commit to dom/ui-apply-at-once; was accepted, 2026-12-09 (user, his answers of 2026-12-09)).

## Decision

The supervisor asked the user about the choices of [ADR-SW0V](SW0V-choices-of-the-apply-at-once-lane.md), each
with a recommendation. The user answered, word for word:

> Q1451 - Q1455 agree

He answered Q1457 with "agree". The recommendations, as the supervisor gave them to the lane:

> (Q1451) the side-bar row gets no Reset button of its own, the Reset of the pop-out serves it

> (Q1453) the Reset of one camera asks no question, only "Reset all" asks

> (Q1454) a change that the server refuses goes back to the applied value, the box shows why, and nothing is sent
> again by itself

> (Q1457) when the settings box closes, a copy made with "Copy to N others" that was not sent with "Update Settings"
> is dropped: the desired config of each other camera goes back to what it was before the copy

The rules:

1. The row of the side bar gets no reset button of its own. The button "Reset" of the box serves it (Q1451).
2. "Reset" of one camera asks no question. Only "Reset all" asks (Q1453).
3. A change that the server refuses goes back to the applied value. The box shows why. Nothing goes again by itself
   (Q1454).
4. When the box closes, a copy of "Copy to N others" that "Update Settings" did not send is dropped. The desired
   config of each other camera goes back to its config from before the copy. The close sends no request (Q1457).

## Reason

The words of the user. The reasons of the recommendations:

1. The row of the side bar opens the box. A reset button in the row needs room that the minimum width of the side
   bar does not give ([ADR-E6TG](E6TG-decision-of-the-user-on-the-minimum-sidebar-width-q1164.md)).
2. A question for one camera slows the user and protects little.
3. A control must show what the camera does. The user can pick the value again.
4. A later small change of camera B sends the whole desired config of B. It must not carry a copied resolution and
   reopen B.

## Consequences

The exact rule of rule 4 is a choice of the lane ([ADR-SW0V](SW0V-choices-of-the-apply-at-once-lane.md) item 18).
The supervisor gave the lane no text of Q1452 and Q1455 to record here: Q1452 is work of another lane.
