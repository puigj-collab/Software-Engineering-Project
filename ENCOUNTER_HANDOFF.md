# Campus Capers — encounter mechanic / UI handoff

Only `encounter.py` and `encounter_ui.py` need to be merged. `encounter_preview.py` is optional for Juan to preview the art.

## What the map developer does

The game uses `World.players`, `World.npcs`, `stage_id`, and `tile_id`. It moves NPCs when `world.move_player()` finishes the player's turn. The map developer should determine whether a player has encountered an NPC **at the appropriate point in their movement/turn sequence**, then open the overlay. The encounter code does not alter movement or advance NPCs.

```python
from encounter import npc_in_interaction_range, npc_from_map
from encounter_ui import EncounterUI

# Once during setup:
ui = EncounterUI(on_cards=choose_encounter_card, on_result=grant_exam_answer)
ui.begin_turn(world.active_player.name)  # once per player's actual turn

# After a player moves (or when the game's rules say an NPC was encountered):
player = world.active_player  # save the moving player BEFORE turn rotation if multiplayer
for npc in world.npcs:
    if npc_in_interaction_range(player, npc, world.boards, allow_adjacent=True):
        ui.open(npc_from_map(npc), player.name, player.stage_id)
        break

# In the event loop, BEFORE passing input to the map:
if ui.is_open and ui.handle_event(event):
    continue

# After drawing the map:
ui.draw(screen)
```

**Important:** In the current `World.move_player()`, the turn advances and NPCs move immediately. Save the moving player before the move, and decide whether encounters should use pre- or post-NPC-movement positions. Do not blindly use `world.active_player` after turn rotation. `npc_in_interaction_range` checks same stage and same tile or cardinal adjacency; the teammate can set `allow_adjacent=False` to require occupying the same tile. It does not trigger on mere visibility. `board.cardinal_connection()` checks tile geometry; the team should decide whether line of sight / walls / valid movement are additionally required.

## Cards callback

```python
def choose_encounter_card(ui):
    # Open the team's card selector and return the chosen card's modifier.
    # Return None if the player cancels. Do not consume a card unless the
    # team's card logic confirms that the card was actually played.
    return None

# Or, once a selected card is confirmed:
ui.set_card_bonus(20)
```

The button and `C` key call `on_cards(ui)`. If no callback is attached, the UI clearly says cards are not connected. It does not invent cards or consume them.

## Result callback

```python
def grant_exam_answer(result, npc, player_name):
    if result.success:
        # Update the team's answer inventory here.
        pass
```

## Inputs

`1` or Persuade button; `2` or Steal button; `C` or Cards button; Enter or Try button; Escape or Return to Map. Once a roll has been made, another attempt cannot occur until the next real turn.

## Local preview

`source .venv313/bin/activate && python encounter_preview.py`

## Tests

`python test_encounter.py` (11 existing tests). UI requires `pygame` to display; this package does not change the team's map, networking, or card files.
