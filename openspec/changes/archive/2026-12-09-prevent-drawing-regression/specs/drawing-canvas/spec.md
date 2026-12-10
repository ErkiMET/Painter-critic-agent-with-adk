# Spec Delta

## ADDED Requirements

### Requirement: Round snapshot and restore
At the start of each Painter turn the session's canvas SHALL be snapshotted. Restoring SHALL replace the canvas with that snapshot. Only the latest snapshot is kept; restoring without a snapshot SHALL leave the canvas unchanged and report that nothing was restored.

#### Scenario: Restore undoes the round
- **WHEN** a snapshot is taken, a red rectangle is drawn, and the canvas is restored
- **THEN** the canvas equals the snapshot and contains no red rectangle

#### Scenario: Restore without snapshot
- **WHEN** restore is called for a session that has no snapshot
- **THEN** the canvas is unchanged and the result says nothing was restored
