# Spec Delta

## ADDED Requirements

### Requirement: Critic is told about no-change rounds
When the canvas after the Painter's turn is pixel-identical to the BEFORE canvas, the Critic SHALL receive a notice that the Painter's changes had no visible effect, so the problem it reported last round is probably not on the canvas, and it should look at the image again and either report a different problem or update the score.

#### Scenario: Painter paints white over white
- **WHEN** the Painter's only change is to fill an area that is already white with white
- **THEN** the Critic's input this round includes the no-change notice

#### Scenario: Visible change
- **WHEN** the Painter's turn changes at least one pixel
- **THEN** the Critic's input this round has no no-change notice

### Requirement: Critic gets the measured change
Every Critic turn SHALL include the number of pixels in which AFTER differs from BEFORE, measured by code, so the Critic cannot wrongly judge a changed round as identical.

#### Scenario: Changed round is reported with its size
- **WHEN** the Painter's turn changes 441 pixels
- **THEN** the Critic's input states that AFTER differs from BEFORE in 441 pixels
