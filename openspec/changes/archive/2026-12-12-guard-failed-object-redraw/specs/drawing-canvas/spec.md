## ADDED Requirements

### Requirement: Failed base draw locks object for the round
When a drawing tool call for an object name fails before any valid draw for that name has succeeded in the current round, the system SHALL lock that object name for the rest of the round. Later drawing calls for a locked name in the same round SHALL return an error without modifying the canvas. Locks SHALL be per session and reset on round snapshot or restore.

#### Scenario: Canvas validation failure locks existing object
- **WHEN** `"tower"` was drawn in round 1, a round 2 snapshot is taken, a round 2 draw call for `"tower"` fails with an invalid color or too few points, and a follow-up valid draw call for `"tower"` is made in round 2
- **THEN** the follow-up call returns an error stating `"tower"` was left unchanged this round, and the canvas still shows round 1's `"tower"` untouched

#### Scenario: Tool-layer argument error locks existing object
- **WHEN** `"tower"` was drawn in round 1, a round 2 snapshot is taken, a drawing tool call for `"tower"` fails pre-invocation argument validation (returning an `{"error": ...}` response), and a follow-up valid draw call for `"tower"` is made in round 2
- **THEN** the follow-up call returns an error stating `"tower"` was left unchanged this round, and round 1's `"tower"` pixels remain unchanged

#### Scenario: Failed first draw on a new object prevents partial creation
- **WHEN** no `"tower"` object exists, a draw call for `"tower"` fails, and a follow-up valid draw call for `"tower"` is made in the same round
- **THEN** the follow-up call is rejected with an error and `"tower"` is not created on the canvas

#### Scenario: Other objects remain drawable while one object is locked
- **WHEN** `"tower"` is locked after a failed base draw in round 2 and the Painter draws `"gull_1"` in the same round
- **THEN** `"gull_1"` succeeds and updates the canvas normally

#### Scenario: Lock resets on next round snapshot and on restore
- **WHEN** `"tower"` is locked in round 2 and `snapshot()` is called for round 3 (or `restore()` reverts round 2)
- **THEN** `"tower"` is unlocked and a valid redraw of `"tower"` succeeds

#### Scenario: Failure on a detail shape after a valid base does not lock the object
- **WHEN** a valid base shape for `"tower"` succeeds in round 2, a subsequent detail draw for `"tower"` fails validation, and another valid detail draw for `"tower"` follows in round 2
- **THEN** the failed detail call returns an error without locking `"tower"`, and the subsequent valid detail draw succeeds on top of the new base

#### Scenario: Delete tool errors do not lock objects and deleting clears any lock
- **WHEN** `delete_object("tower")` fails because `"tower"` does not exist, or `delete_object("tower")` is called while `"tower"` is locked
- **THEN** a failed `delete_object` does not lock `"tower"`, and a valid `delete_object` deletes `"tower"` and removes any lock on it

#### Scenario: Locks are isolated per session and ignore missing or blank names
- **WHEN** `"tower"` fails in session A, or a tool error occurs with a missing, non-string, or whitespace-only `name`
- **THEN** `"tower"` remains unlocked in session B, and missing or blank names do not raise an exception or lock any object
