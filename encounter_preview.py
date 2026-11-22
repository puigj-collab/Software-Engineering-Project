"""Standalone preview: python encounter_preview.py
No map code is modified. Uses the actual map's Professor / TA1 NPC names.
"""
import pygame
from encounter import ProfessorTA
from encounter_ui import EncounterUI

NPCS = [
    ProfessorTA('npc-kunsela','Professor','Professor','kunsela'),
    ProfessorTA('npc-donovan','TA1','TA','campus'),
]

def main():
    pygame.init()
    screen=pygame.display.set_mode((1280,720))
    pygame.display.set_caption('Campus Capers | Encounter Preview')
    clock=pygame.time.Clock()
    ui=EncounterUI()
    ui.begin_turn('Player 1')
    idx=0;turn=1;notice='E: encounter  |  LEFT/RIGHT: NPC  |  N: new turn'
    font=pygame.font.SysFont('couriernew',26,True)
    running=True
    while running:
        for event in pygame.event.get():
            if event.type==pygame.QUIT:running=False;continue
            if ui.is_open:
                ui.handle_event(event)
                continue
            if event.type==pygame.KEYDOWN:
                if event.key==pygame.K_ESCAPE:running=False
                elif event.key in (pygame.K_LEFT,pygame.K_RIGHT):
                    idx=(idx+(1 if event.key==pygame.K_RIGHT else -1))%len(NPCS)
                elif event.key==pygame.K_e:
                    npc=NPCS[idx]
                    if not ui.open(npc,'Player 1',npc.location):notice=ui.notice or 'Unavailable'
                elif event.key==pygame.K_n:
                    ui.begin_turn('Player 1');turn+=1;notice='New turn: encounter ready'
        screen.fill((27,38,58))
        lines=['CAMPUS CAPERS  /  ENCOUNTER PREVIEW',f'NPC: {NPCS[idx].name}  |  Stage: {NPCS[idx].location}',f'TURN {turn}',notice,'E: Open encounter   LEFT/RIGHT: NPC   N: Next turn','Inside: 1 Persuade   2 Steal   C Cards   ENTER Attempt   ESC Close','Cards button requires team callback; preview does not fake cards.']
        for i,line in enumerate(lines):
            screen.blit(font.render(line,True,(245,221,173)),(65,65+i*65))
        ui.draw(screen)
        pygame.display.flip();clock.tick(60)
    pygame.quit()

if __name__=='__main__':main()
