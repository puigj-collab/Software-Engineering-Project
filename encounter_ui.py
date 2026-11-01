"""Standalone Pygame demonstration of the Campus Capers encounter system.

Run: python3 encounter_ui.py
No changes to the team's map, networking, or card system are required.
"""
import pygame
from encounter import (EncounterAction, EncounterSession, EncounterTracker,
                       ProfessorTA, context_for_npc)

WIDTH, HEIGHT = 960, 620
BG = (14, 23, 39)
PANEL = (28, 42, 65)
PANEL2 = (39, 56, 81)
WHITE = (240, 245, 250)
MUTED = (175, 193, 213)
ACCENT = (89, 178, 235)
GREEN = (91, 202, 153)
RED = (238, 121, 119)
GOLD = (237, 194, 103)


def text(screen, font, value, x, y, color=WHITE):
    screen.blit(font.render(str(value), True, color), (x, y))


def button(screen, font, rect, label, enabled=True, selected=False):
    color = ACCENT if selected else PANEL2 if enabled else (44, 52, 66)
    pygame.draw.rect(screen, color, rect, border_radius=12)
    text(screen, font, label, rect.x + 16, rect.y + (rect.h - font.get_height()) // 2,
         BG if selected else WHITE if enabled else MUTED)


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption('Campus Capers | Encounter UI Demo')
    clock = pygame.time.Clock()
    title = pygame.font.SysFont('arial', 32, bold=True)
    heading = pygame.font.SysFont('arial', 23, bold=True)
    body = pygame.font.SysFont('arial', 19)
    small = pygame.font.SysFont('arial', 15)

    npc = ProfessorTA('prof-science-01', 'Professor Morgan', 'Professor', 'Science Building')
    player_name = 'Juan'
    player_location = 'Science Building'
    tracker = EncounterTracker()
    tracker.begin_turn(player_name)
    session = EncounterSession(tracker=tracker)
    action = EncounterAction.PERSUASION
    bonus = False
    feedback = 'Choose an action, then attempt the encounter.'
    feedback_color = MUTED

    def start_encounter():
        nonlocal session
        session = EncounterSession(tracker=tracker)
        return session.start(context_for_npc(player_name, player_location, npc))

    start_encounter()
    persuasion_rect = pygame.Rect(58, 284, 240, 56)
    theft_rect = pygame.Rect(318, 284, 240, 56)
    bonus_rect = pygame.Rect(58, 366, 500, 44)
    attempt_rect = pygame.Rect(58, 440, 500, 58)
    turn_rect = pygame.Rect(58, 524, 500, 48)

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                running = False
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                pos = event.pos
                if persuasion_rect.collidepoint(pos):
                    action = EncounterAction.PERSUASION
                elif theft_rect.collidepoint(pos):
                    action = EncounterAction.THEFT
                elif bonus_rect.collidepoint(pos):
                    bonus = not bonus
                elif attempt_rect.collidepoint(pos):
                    if not tracker.can_attempt(player_name):
                        feedback = 'Already attempted this turn. Start next turn to retry.'
                        feedback_color = GOLD
                    else:
                        try:
                            if session.status.value != 'ready':
                                refusal = start_encounter()
                                if refusal:
                                    raise ValueError(refusal.value)
                            result = session.attempt(action, card_bonus=20 if bonus else 0)
                            feedback = ('SUCCESS: Exam answer obtained!' if result.success
                                        else 'FAILED: No exam answer obtained.')
                            feedback += f' Roll {result.roll} / chance {result.final_chance}%.'
                            feedback_color = GREEN if result.success else RED
                        except (ValueError, RuntimeError) as exc:
                            feedback = str(exc)
                            feedback_color = RED
                elif turn_rect.collidepoint(pos):
                    tracker.begin_turn(player_name)
                    refusal = start_encounter()
                    feedback = 'New turn started. You can attempt another encounter.' if not refusal else refusal.value
                    feedback_color = GREEN if not refusal else RED

        screen.fill(BG)
        text(screen, small, 'CAMPUS CAPERS  /  STANDALONE FEATURE DEMO', 58, 28, ACCENT)
        text(screen, title, 'Professor / TA Encounter', 58, 58)
        pygame.draw.rect(screen, PANEL, (40, 112, 880, 475), border_radius=20)
        text(screen, heading, npc.name, 58, 133)
        text(screen, body, f'Role: {npc.role}     Location: {npc.location}', 58, 171, MUTED)
        text(screen, small, f'Player: {player_name}     Turn: {tracker._turns[player_name]}', 58, 205, MUTED)
        text(screen, heading, 'Choose an action', 58, 245)
        button(screen, body, persuasion_rect, 'Persuasion  (50%)', selected=action == EncounterAction.PERSUASION)
        button(screen, body, theft_rect, 'Theft  (40%)', selected=action == EncounterAction.THEFT)
        pygame.draw.rect(screen, PANEL2, bonus_rect, border_radius=10)
        text(screen, body, ('[X]' if bonus else '[ ]') + ' Demo card bonus (+20%)', 72, 376)
        chance = (50 if action == EncounterAction.PERSUASION else 40) + (20 if bonus else 0)
        text(screen, body, f'Success chance: {chance}%', 620, 304, GOLD)
        text(screen, small, 'Card toggle simulates a bonus.', 620, 338, MUTED)
        text(screen, small, 'No card is consumed.', 620, 361, MUTED)
        button(screen, body, attempt_rect, 'Attempt encounter', enabled=tracker.can_attempt(player_name))
        button(screen, body, turn_rect, 'Start next turn (demo)', selected=True)
        text(screen, small, feedback[:100], 58, 592, feedback_color)
        text(screen, small, f'Encounter history entries: {len(tracker.history)}', 620, 470, MUTED)
        text(screen, small, 'ESC to exit', 620, 495, MUTED)
        pygame.display.flip()
        clock.tick(60)
    pygame.quit()


if __name__ == '__main__':
    main()
