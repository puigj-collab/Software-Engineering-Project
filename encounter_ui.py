"""Campus Capers: map-ready dramatic NPC confrontation overlay.

Game owns map/movement/turns. Instantiate EncounterUI(on_cards=..., on_result=...).
Call ui.open(npc, player_name, player_location) only after a map collision / interaction.
Call ui.begin_turn(player_name) once per actual player turn, ui.handle_event(event)
while open, and ui.draw(screen) after drawing the map.

Card callback: on_cards(ui) -> int bonus (or None to leave unchanged).
Result callback: on_result(result, npc, player_name) for inventory / rewards.
No card is fabricated or consumed by this module.
"""
import math
import pygame
from encounter import EncounterAction, EncounterSession, EncounterTracker, context_for_npc

INK=(13,18,30); DEEP=(24,32,51); GOLD=(255,202,94); PAPER=(249,235,201)
MUTED=(170,185,196); RED=(243,103,105); MINT=(104,225,174); PURPLE=(130,99,183)
THEMES = {
    'npc-library': ((73,112,103),(126,74,62),(222,172,128),(106,166,121),'books'),
    'npc-kunsela': ((72,109,117),(53,52,59),(214,166,124),(220,221,205),'board'),
    'npc-donovan': ((90,104,141),(161,103,58),(226,178,133),(81,128,184),'lockers'),
    'npc-campus': ((116,100,129),(49,48,62),(186,129,96),(127,89,152),'office'),
    'npc-student': ((95,101,151),(111,64,126),(221,160,122),(200,110,94),'lounge'),
}

def _r(s,c,x,y,w,h): pygame.draw.rect(s,c,(int(x),int(y),int(w),int(h)))

def _portrait(npc, tick, resolved):
    """Original exaggerated, looming pixel character and comic confrontation set."""
    key = npc.npc_id if npc.npc_id in THEMES else ('npc-donovan' if 'ta' in npc.role.lower() else 'npc-kunsela')
    bg,hair,skin,shirt,kind = THEMES[key]
    low=pygame.Surface((320,165)); low.fill(bg)
    _r(low,tuple(max(0,v-22) for v in bg),0,115,320,50)
    for x in range(0,320,20):
        pygame.draw.line(low,tuple(min(255,v+22) for v in bg),(160,80),(x,0),1)
    if kind=='books':
        for x in (8,250):
            _r(low,(72,51,53),x,8,62,105)
            for yy in (15,47,79):
                for j in range(8): _r(low,[(236,177,96),(113,175,157),(185,111,134)][j%3],x+5+j*7,yy,5,25)
    elif kind=='board':
        _r(low,(60,54,47),8,11,112,84);_r(low,(35,78,67),13,16,102,74)
        for i in range(4):_r(low,(189,220,183),20,30+i*13,78-i*11,2)
    elif kind=='lockers':
        for x in (10,254):
            for i in range(3):
                _r(low,(72,84,113),x+i*18,13,17,100);_r(low,(151,172,193),x+i*18+4,26,8,2)
    elif kind=='office':
        _r(low,(54,79,85),10,13,105,86);_r(low,(157,197,205),16,19,93,74)
        _r(low,(90,59,54),233,112,87,30)
    else:
        for x in (10,247):_r(low,(98,68,113),x,95,64,40);_r(low,(164,129,172),x,88,64,15)
        _r(low,(56,69,92),15,15,52,75)
    bob=round(math.sin(tick*.003)*2)
    cx=164; y=15+bob
    # Looming shoulders and oversized face. Portrait intentionally fills scene.
    _r(low,(17,23,35),cx-86,y+95,172,70)
    _r(low,shirt,cx-79,y+99,158,66)
    _r(low,skin,cx-24,y+86,48,27)
    _r(low,(28,31,44),cx-66,y+12,132,93)
    _r(low,skin,cx-59,y+25,118,78)
    _r(low,hair,cx-64,y+7,128,33)
    _r(low,hair,cx-64,y+29,14,52);_r(low,hair,cx+50,y+29,14,52)
    # Menacing eyebrows and stare, with comic glint.
    _r(low,(37,34,42),cx-45,y+50,37,9);_r(low,(37,34,42),cx+9,y+50,37,9)
    _r(low,(246,243,220),cx-44,y+61,38,19);_r(low,(246,243,220),cx+7,y+61,38,19)
    _r(low,(23,31,42),cx-26,y+62,14,18);_r(low,(23,31,42),cx+20,y+62,14,18)
    _r(low,(255,255,255),cx-22,y+63,4,5);_r(low,(255,255,255),cx+24,y+63,4,5)
    _r(low,(129,75,70),cx-15,y+91,30,5)
    if resolved:
        _r(low,(251,223,191),cx-18,y+90,36,5)
    if 'ta' in npc.role.lower() or kind=='lockers':
        _r(low,(58,88,149),cx-68,y+8,136,18);_r(low,(58,88,149),cx+40,y+22,42,8)
    elif kind=='board':
        for x in (cx-48,cx+7):
            pygame.draw.rect(low,(42,48,54),(x,y+59,42,25),3)
        _r(low,(42,48,54),cx-7,y+66,14,3)
    elif kind=='books':
        _r(low,hair,cx+50,y+13,27,25)
    elif kind=='office':
        _r(low,GOLD,cx-8,y+112,16,40)
    else:
        _r(low,(54,55,72),cx-70,y+42,17,42);_r(low,(54,55,72),cx+53,y+42,17,42)
    # Panic sweat / suspicion symbols.
    _r(low,(112,220,247),cx+74,y+54,6,19)
    _r(low,(112,220,247),cx+76,y+76,7,7)
    return pygame.transform.scale(low,(768,396))

class EncounterUI:
    """Pygame overlay; no direct dependencies on teammates' map or card classes."""
    def __init__(self, tracker=None, on_cards=None, on_result=None):
        self.tracker=tracker if tracker is not None else EncounterTracker()
        self.on_cards=on_cards
        self.on_result=on_result
        self.npc=None; self.player_name=None; self.session=None
        self.action=EncounterAction.PERSUASION
        self.card_bonus=0; self.message=''; self.details=''; self._result=None
        self._buttons={}; self._fonts=None; self._notice=None

    @property
    def is_open(self): return self.npc is not None
    @property
    def last_result(self): return self._result
    @property
    def notice(self): return self._notice

    def begin_turn(self, player_name):
        """Call exactly once at the start of that player's actual game turn."""
        self.tracker.begin_turn(player_name)

    def open(self,npc,player_name,player_location,card_bonus=0):
        """Map calls on valid proximity; returns False on location/cooldown refusal."""
        if self.is_open:return False
        session=EncounterSession(tracker=self.tracker)
        refusal=session.start(context_for_npc(player_name,player_location,npc))
        if refusal is not None:
            self._notice=refusal.value
            return False
        self.npc=npc;self.player_name=player_name;self.session=session
        self.card_bonus=int(card_bonus);self.action=EncounterAction.PERSUASION
        self._result=None;self._notice=None
        self.message='YOU HAVE BEEN SPOTTED.'
        self.details='That look says: "Where is your homework?"'
        return True

    def close(self):
        self.npc=None;self.player_name=None;self.session=None;self._buttons={}

    def choose(self,action):
        if self.is_open and self._result is None:self.action=action

    def cards(self):
        """Delegates card selection to team code; no synthetic card inventory."""
        if not self.is_open or self._result is not None:return
        if self.on_cards is None:
            self.message='CARD DECK NOT CONNECTED'
            self.details='Your teammate can attach a card selector callback.'
            return
        try:
            value=self.on_cards(self)
            if value is not None:
                self.card_bonus=int(value)
                self.message='CARD BONUS APPLIED!'
                self.details=f'Encounter modifier: {self.card_bonus:+d}%'
        except (ValueError,TypeError) as exc:
            self.message='CARD SELECTION FAILED';self.details=str(exc)

    def set_card_bonus(self,bonus):
        """Alternative to returning a bonus from the card callback."""
        self.card_bonus=int(bonus)

    def attempt(self):
        if not self.is_open or self._result is not None:return None
        try:
            result=self.session.attempt(self.action,card_bonus=self.card_bonus)
            self._result=result
            self.message='EXAM ANSWERS SECURED!' if result.success else 'THE STARE WAS TOO POWERFUL!'
            self.details=f'Roll {result.roll}/100   |   Chance {result.final_chance}%   |   {result.action.value.upper()}'
            if self.on_result is not None:self.on_result(result,self.npc,self.player_name)
            return result
        except (ValueError,RuntimeError) as exc:
            self.message='ENCOUNTER UNAVAILABLE';self.details=str(exc)
            return None

    def handle_event(self,event):
        if not self.is_open:return False
        if event.type==pygame.KEYDOWN:
            if event.key==pygame.K_ESCAPE:self.close()
            elif event.key in (pygame.K_1,pygame.K_KP1):self.choose(EncounterAction.PERSUASION)
            elif event.key in (pygame.K_2,pygame.K_KP2):self.choose(EncounterAction.THEFT)
            elif event.key in (pygame.K_c,pygame.K_3):self.cards()
            elif event.key in (pygame.K_RETURN,pygame.K_KP_ENTER,pygame.K_SPACE):self.attempt()
            return True
        if event.type==pygame.MOUSEBUTTONDOWN and event.button==1:
            for key,rect in self._buttons.items():
                if rect.collidepoint(event.pos):
                    if key=='persuade':self.choose(EncounterAction.PERSUASION)
                    elif key=='steal':self.choose(EncounterAction.THEFT)
                    elif key=='cards':self.cards()
                    elif key=='attempt':self.attempt()
                    elif key=='close':self.close()
                    break
            return True
        return event.type in (pygame.MOUSEBUTTONUP,pygame.KEYUP)

    def draw(self,screen):
        if not self.is_open:return
        w,h=screen.get_size();scale=min(w/960,h/640)
        ox=(w-960*scale)/2;oy=(h-640*scale)/2
        s=pygame.Surface((960,640),pygame.SRCALPHA)
        s.fill((7,11,22,222))
        _r(s,GOLD,66,22,828,596);_r(s,INK,72,28,816,584)
        # Confrontation comic header and portrait.
        _r(s,PURPLE,86,43,788,48)
        _r(s,GOLD,86,88,788,4)
        if self._fonts is None:
            self._fonts=(pygame.font.SysFont('couriernew',31,True),pygame.font.SysFont('couriernew',21,True),pygame.font.SysFont('couriernew',16,True))
        big,mid,small=self._fonts
        def label(text,x,y,font=mid,color=PAPER):s.blit(font.render(str(text),False,color),(x,y))
        label('CAMPUS CAPERS  //  NPC CONFRONTATION',108,53,mid,GOLD)
        s.blit(_portrait(self.npc,pygame.time.get_ticks(),self._result is not None),(96,100))
        # Pixel comic dialogue bubble.
        _r(s,INK,112,403,736,98);_r(s,GOLD,116,407,728,90);_r(s,DEEP,121,412,718,80)
        label(self.npc.name.upper()[:30],139,419,big,GOLD)
        label(f'{self.npc.role.upper()}  |  {self.npc.location.upper()}'[:66],140,453,small,MUTED)
        label(self.message[:62],140,476,small,MINT if self._result and self._result.success else PAPER)
        label(self.details[:88],102,508,small,MUTED)
        self._buttons={}
        def button(key,text,x,y,bw,bh=46,selected=False,enabled=True):
            r=pygame.Rect(x,y,bw,bh);self._buttons[key]=r
            color=(87,117,113) if selected else (51,68,90)
            if not enabled:color=(41,48,59)
            _r(s,GOLD if selected else (120,143,159),x,y,bw,bh)
            _r(s,color,x+3,y+3,bw-6,bh-6)
            label(text,x+(bw-mid.size(text)[0])//2,y+12,mid,PAPER if enabled else MUTED)
        locked=self._result is not None
        button('persuade','[1] PERSUADE',92,537,208,selected=self.action==EncounterAction.PERSUASION,enabled=not locked)
        button('steal','[2] STEAL',308,537,169,selected=self.action==EncounterAction.THEFT,enabled=not locked)
        button('cards','[C] CARDS',485,537,169,enabled=not locked)
        button('attempt','[ENTER] TRY',662,537,206,enabled=not locked)
        chance=max(0,min(100,(50 if self.action==EncounterAction.PERSUASION else 40)+self.card_bonus))
        label(f'CHANCE {chance}%  /  CARD {self.card_bonus:+d}%  /  ONE ATTEMPT PER TURN',100,593,small,GOLD)
        label('[ESC] RETURN TO MAP',674,593,small,MUTED)
        self._buttons['close']=pygame.Rect(674,588,200,23)
        screen.blit(pygame.transform.scale(s,(round(960*scale),round(640*scale))),(round(ox),round(oy)))
        self._buttons={key:pygame.Rect(round(ox+r.x*scale),round(oy+r.y*scale),round(r.w*scale),round(r.h*scale)) for key,r in self._buttons.items()}
