
 ################################################
##     pygame-based implementation of xshm     ##
################################################

import os
try:
    from . import sdlaudio
except ImportError:
    import sdlaudio
sdlaudio.setup()     # before pygame initializes its sound
import time
import pygame
from pygame.locals import *
try:
    from .modes import KeyPressed, KeyReleased
except ImportError:
    from modes import KeyPressed, KeyReleased


class Display:
    musthidemouse = 0
    mousevisible = 1

    def __init__(self, width, height, title, transparency='yes',
                 fullscreen='no', zoom='100%', smooth='yes',
                 smoothfast='yes', controller='yes'):
        self.use_transparency = not transparency.startswith('n')
        self.use_fullscreen = fullscreen.startswith('y')
        if zoom.endswith('%'):
            zoom = zoom[:-1]
        scale = float(zoom) / 100.0
        iscale = int(scale+0.001)
        if abs(scale - iscale) < 0.002:
            scale = iscale
        self.scale = scale
        self.smooth = smooth.startswith('y')
        self.smoothfast = smoothfast.startswith('y')
        use_controller = not (controller.startswith('n') or controller == 'off')

        # Initialize pygame
        pygame.init()

        # Set the display mode
        self.width = width
        self.height = height
        self.title = title
        self.set_display_mode()
        self.offscreen = pygame.Surface((width, height))
        #decorate the game window
        pygame.display.set_caption(title)
        #pygame.mouse.set_visible(0)
        self.tbcache = None, None
        self.events_key = []
        self.events_mouse = []
        self.prevposition = None
        self.swallowed = {}
        EVENT_HANDLERS[KEYDOWN] = self.keydown_handler
        EVENT_HANDLERS[KEYUP] = self.keyup_handler
        EVENT_HANDLERS[MOUSEBUTTONDOWN] = self.mousebuttondown_handler
        self.joysticks = None
        if use_controller:
            self.joysticks = Joysticks(self.joystick_key)
            for etype in JOYSTICK_EVENTS:
                EVENT_HANDLERS[etype] = self.joysticks.event

    def set_display_mode(self):
        scaled = getattr(self, 'scaled_mode', None)
        if scaled is not None and scaled != self.use_fullscreen:
            # SDL cannot drop the SCALED flag of a window: start afresh
            pygame.display.quit()
            pygame.display.init()
            self.mousevisible = 1
        if self.use_fullscreen:
            # "desktop" full screen: SDL scales the game image to fit the
            # screen, keeping its proportions, and maps the mouse back
            self.screen = pygame.display.set_mode((self.width, self.height),
                                                  FULLSCREEN | SCALED)
        else:
            size = (int(self.width * self.scale),
                    int(self.height * self.scale))
            self.screen = pygame.display.set_mode(size, RESIZABLE)
        self.scaled_mode = self.use_fullscreen
        pygame.display.set_caption(self.title)
        self.screensize = self.screen.get_size()
        self.compute_viewport()

    def compute_viewport(self):
        # where the game image goes on the screen: (x, y, w, h, scale).
        # In a window, the game is scaled to fill it (keeping its
        # proportions), so the window can be resized or maximised.
        sw, sh = self.screen.get_size()
        if self.use_fullscreen:
            scale = 1      # SDL does the scaling
        else:
            scale = min(float(sw) / self.width, float(sh) / self.height)
        w = int(self.width * scale)
        h = int(self.height * scale)
        self.viewport = ((sw - w) // 2, (sh - h) // 2, w, h, scale)
        self.screen.fill((0, 0, 0))

    def toggle_fullscreen(self):
        self.use_fullscreen = not self.use_fullscreen
        self.set_display_mode()

    def controlkey(self, key):
        # the client's own keys (see pclient.Playfield.control())
        return CONTROL_KEYS.get(key)

    def keydown_handler(self, e):
        # F11 or Alt+Enter toggle full screen; Esc leaves full screen, and
        # quits when in a window
        if e.key == K_ESCAPE and not self.use_fullscreen:
            raise SystemExit
        if (e.key == K_F11 or (e.key == K_RETURN and e.mod & KMOD_ALT) or
            (e.key == K_ESCAPE and self.use_fullscreen)):
            self.swallowed[e.key] = 1     # don't send its release either
            self.toggle_fullscreen()
            return
        self.showmouse(not self.musthidemouse)
        self.events_key.append((e.key, KeyPressed))
        del self.events_key[:-16]

    def keyup_handler(self, e):
        if self.swallowed.pop(e.key, None):
            return
        self.events_key.append((e.key, KeyReleased))
        del self.events_key[:-16]

    def joystick_key(self, keysym, event):
        if event == KeyPressed:
            self.showmouse(not self.musthidemouse)
        self.events_key.append((keysym, event))
        del self.events_key[:-16]

    def mousebuttondown_handler(self, e):
        self.showmouse(1)
        self.events_mouse.append(self.fixpos(e.pos))
        del self.events_mouse[:-8]

    def pixmap(self, w, h, data, colorkey=-1):
        img = pygame.image.frombytes(data, (w, h), "RGB")
        if colorkey >= 0:
            r = colorkey & 0xFF
            g = (colorkey >> 8) & 0xFF
            b = (colorkey >> 16) & 0xFF
            img.set_colorkey([r, g, b])
        return img   # not optimized -- must use getopticon()

    def getopticon(self, pixmap, rect, alpha=255):
        if not self.use_transparency:
            alpha = 255
        img = pixmap.subsurface(rect)
        colorkey = pixmap.get_colorkey()
        if alpha == 255 and not colorkey:
            return img.convert(self.offscreen)
        else:
            if colorkey:
                img.set_colorkey(colorkey, RLEACCEL)
            if alpha < 255:
                img.set_alpha(alpha, RLEACCEL)
            img = img.convert_alpha(self.offscreen)
            img.set_alpha(255, RLEACCEL)
            return img

##    def vflipppm(self, img):
##        w, h = img.get_size()
##        colorkey = img.get_colorkey()
##        data = pygame.image.tostring(img, "RGB", 1)
##        flipimg = pygame.image.fromstring(data, (w, h), "RGB")
##        flipimg.set_colorkey(colorkey, RLEACCEL)
##        return flipimg, h

    def getppm(self, rect):
        bkgnd = pygame.Surface(rect[2:])
        bkgnd.blit(self.offscreen, (0, 0), rect)
        return bkgnd

    def putppm(self, x, y, bitmap, rect=None):
        if rect:
            self.offscreen.blit(bitmap, (x, y), rect)
        else:
            self.offscreen.blit(bitmap, (x, y))

    def flip(self):
        offscreen = self.offscreen
        if self.screen.get_size() != self.screensize:
            self.screensize = self.screen.get_size()   # window resized
            self.compute_viewport()
        x, y, w, h, scale = self.viewport
        if (w, h) != offscreen.get_size():
            if (scale == 2 and self.smoothfast and
                (w, h) == (self.width*2, self.height*2)):
                offscreen = pygame.transform.scale2x(offscreen)
            elif self.smooth:
                offscreen = pygame.transform.smoothscale(offscreen, (w, h))
            else:
                offscreen = pygame.transform.scale(offscreen, (w, h))
        self.screen.blit(offscreen, (x, y))
        pygame.display.flip()
        events_dispatch()

    def close(self):
        self.showmouse(1)
        pygame.display.quit()

    def clear(self):
        self.offscreen.fill([0,0,0,])

    def fixpos(self, pos):
        # screen coordinates -> game coordinates
        (x, y) = pos
        x0, y0, w, h, scale = self.viewport
        return (int((x - x0) / scale), int((y - y0) / scale))

    def events_poll(self):
        while 1:
            e = pygame.event.poll()
            if e.type == NOEVENT:
                break
            elif e.type == KEYDOWN:
                self.events_key.append((e.key, KeyPressed))
                del self.events_key[:-16]
            elif e.type == KEYUP:
                self.events_key.append((e.key, KeyReleased))
                del self.events_key[:-16]
            elif e.type == MOUSEBUTTONDOWN:
                self.events_mouse.append(self.fixpos(e.pos))
                del self.events_mouse[:-8]
            elif e.type == ENDMUSICEVENT:
                self.next_music()
            elif e.type == QUIT:
                raise SystemExit

    def keyevents(self):
        events_dispatch()
        if self.joysticks:
            self.joysticks.repeat()
        events = self.events_key
        self.events_key = []
        return events

    def pointermotion(self):
        position = pygame.mouse.get_pos()
        if position != self.prevposition:
            self.showmouse(1)
            self.prevposition = position
            return self.fixpos(position)
        else:
            return None

    def mouseevents(self):
        events_dispatch()
        events = self.events_mouse
        self.events_mouse = []
        return events

    def selectlist(self):
        return []

    def taskbar(self, rect):
        (x, y, w, h) = rect
        tbs, tbh = self.tbcache
        if tbh != h:
            tbs = pygame.Surface((32, h)).convert_alpha(self.offscreen)
            alpha_f = 256.0 / h
            for j in range(h):
                tbs.fill((128, 128, 255, int(j*alpha_f)),
                         (0, j, 32, 1))
            self.tbcache = tbs, h
        for i in range(x, x+w, 32):
            dw = x+w-i
            if dw < 32:
                self.offscreen.blit(tbs, (i, y), (0, 0, dw, h))
            else:
                self.offscreen.blit(tbs, (i, y))

    def settaskbar(self, tb_visible):
        self.showmouse(1)
        self.musthidemouse = not tb_visible # and self.use_fullscreen

    def showmouse(self, v):
        if v != self.mousevisible:
            self.mousevisible = v
            pygame.mouse.set_visible(v)


# Game controllers: their buttons, sticks and D-pads arrive as keys of
# their own, which the players choose during key definition like any
# key.  The raw joystick API, so no controller database or mapping.
JOYKEY_BASE = 0x20000000    # no key of pygame has such a number
JOY_BUTTON, JOY_AXIS_NEG, JOY_AXIS_POS, JOY_HAT = range(4)
AXIS_PRESS = 0.5            # from the axis' resting position
AXIS_RELEASE = 0.3
AXIS_REST = 0.9             # an axis that starts there rests there
AXIS_END = 0.9999           # get_axis() is /32768, the events /32767
AXIS_CENTER = 0.25          # first event in here: not resting at an end
REPEAT_DELAY = 0.5          # as the keys, see pygame.key.set_repeat()
REPEAT_INTERVAL = 0.77
HAT_DIRECTIONS = ((-1, 0), (1, 0), (0, 1), (0, -1))   # left right up down

JOYSTICK_EVENTS = [JOYBUTTONDOWN, JOYBUTTONUP, JOYAXISMOTION, JOYHATMOTION]
JOYSTICK_EVENTS += [getattr(pygame, name) for name in
                    ('JOYDEVICEADDED', 'JOYDEVICEREMOVED')
                    if hasattr(pygame, name)]       # pygame 2


def joystick_id(joystick):
    try:
        return joystick.get_instance_id()   # pygame 2
    except AttributeError:
        return joystick.get_id()


class Joysticks:

    def __init__(self, key):
        self.key = key              # key(keysym, KeyPressed/KeyReleased)
        self.pads = {}              # {joystick id: Pad}
        try:
            pygame.joystick.init()
            for index in range(pygame.joystick.get_count()):
                self.add(index)
        except pygame.error:
            pass

    def add(self, index):
        try:
            joystick = pygame.joystick.Joystick(index)
            joystick.init()
        except pygame.error:
            return
        jid = joystick_id(joystick)
        if jid not in self.pads:
            used = [pad.slot for pad in self.pads.values()]
            slot = min(set(range(len(used) + 1)) - set(used))
            self.pads[jid] = Pad(joystick, slot)

    def event(self, e):
        if e.type == getattr(pygame, 'JOYDEVICEADDED', None):
            self.add(e.device_index)
            return
        pad = self.pads.get(getattr(e, 'instance_id', getattr(e, 'joy', None)))
        if pad is None:
            return
        if e.type == getattr(pygame, 'JOYDEVICEREMOVED', None):
            for keysym in list(pad.held):
                self.release(pad, keysym)
            del self.pads[e.instance_id]
        elif e.type == JOYBUTTONDOWN:
            self.press(pad, pad.keysym(JOY_BUTTON, e.button))
        elif e.type == JOYBUTTONUP:
            self.release(pad, pad.keysym(JOY_BUTTON, e.button))
        elif e.type == JOYAXISMOTION:
            if e.axis in pad.unknown:
                pad.unknown.discard(e.axis)
                if abs(e.value) > AXIS_REST:
                    pad.rest[e.axis] = e.value      # a trigger, at rest
                    return
                if abs(e.value) < AXIS_CENTER:
                    pad.rest.pop(e.axis, None)
            offset = e.value - pad.rest.get(e.axis, 0.0)
            old = pad.axes.get(e.axis, 0)
            if abs(offset) < AXIS_RELEASE:
                pad.centred.add(e.axis)
            if old and abs(offset) < AXIS_RELEASE or old * offset < 0:
                self.release(pad, pad.keysym(
                    JOY_AXIS_POS if old > 0 else JOY_AXIS_NEG, e.axis))
                old = 0
            # a stick let go springs back past its centre: the other
            # direction is pressed only after the axis came back to rest
            if not old and abs(offset) > AXIS_PRESS and e.axis in pad.centred:
                pad.centred.discard(e.axis)
                old = 1 if offset > 0 else -1
                self.press(pad, pad.keysym(
                    JOY_AXIS_POS if old > 0 else JOY_AXIS_NEG, e.axis))
            pad.axes[e.axis] = old
        elif e.type == JOYHATMOTION:
            old = pad.hats.get(e.hat, (0, 0))
            for n, (dx, dy) in enumerate(HAT_DIRECTIONS):
                was = (dx and old[0] == dx) or (dy and old[1] == dy)
                now = (dx and e.value[0] == dx) or (dy and e.value[1] == dy)
                if was and not now:
                    self.release(pad, pad.keysym(JOY_HAT, e.hat * 4 + n))
                elif now and not was:
                    self.press(pad, pad.keysym(JOY_HAT, e.hat * 4 + n))
            pad.hats[e.hat] = tuple(e.value)

    def press(self, pad, keysym):
        if keysym not in pad.held:
            pad.held[keysym] = time.monotonic() + REPEAT_DELAY
            self.key(keysym, KeyPressed)

    def release(self, pad, keysym):
        if pad.held.pop(keysym, None) is not None:
            self.key(keysym, KeyReleased)

    def repeat(self):
        now = time.monotonic()
        for pad in self.pads.values():
            for keysym, when in list(pad.held.items()):
                if now >= when:
                    pad.held[keysym] = max(when + REPEAT_INTERVAL, now)
                    self.key(keysym, KeyPressed)


class Pad:

    def __init__(self, joystick, slot):
        self.joystick = joystick    # kept open
        self.slot = slot            # the same keys after unplug and replug
        self.held = {}              # {keysym: time of the next repeat}
        self.axes = {}              # {axis: -1, 0 or 1}
        self.hats = {}              # {hat: (x, y)}
        # some axes rest away from 0: triggers often rest at -1.0.  An
        # axis at exactly 0.0 or at an end may not have reported yet:
        # SDL's first event of an axis is where SDL has it resting.
        self.rest = {}
        self.unknown = set()
        self.centred = set(range(joystick.get_numaxes()))
        for axis in range(joystick.get_numaxes()):
            value = joystick.get_axis(axis)
            if abs(value) > AXIS_PRESS:
                self.rest[axis] = value
            if value == 0.0 or abs(value) >= AXIS_END:
                self.unknown.add(axis)

    def keysym(self, kind, number):
        return JOYKEY_BASE | (self.slot << 16) | (kind << 12) | number


def quit_handler(e):
    raise SystemExit

CONTROL_KEYS = {
    K_F7: 'volume-down',
    K_F8: 'volume-up',
    K_F9: 'mute',
    }

EVENT_HANDLERS = {
    QUIT: quit_handler,
    }

def events_dispatch(handlers = EVENT_HANDLERS):
    while 1:
        e = pygame.event.poll()
        if e.type == NOEVENT:
            break
        elif e.type in handlers:
            handlers[e.type](e)


def htmloptionstext(nameval):
    return '''
<%s> Full Screen (F11 or Alt+Enter to switch, Esc to leave)</input><%s><br>
<%s> Draw slightly transparent bubbles</input><%s><br>
Scale image by <%s size=5>%%<br>
<%s> Smoothed scaled image</input><%s><br>
<%s> Semi-smoothed scaled image (for 200%% only)</input><%s><br>
<%s> Controller Input</input><%s><br>
''' % (nameval("checkbox", "fullscreen", "yes", default="no"),
       nameval("hidden", "fullscreen", "no"),
       nameval("checkbox", "transparency", "yes", default="yes"),
       nameval("hidden", "transparency", "no"),
       nameval("text", "zoom", default="100"),
       nameval("checkbox", "smooth", "yes", default="yes"),
       nameval("hidden", "smooth", "no"),
       nameval("checkbox", "smoothfast", "yes", default="no"),
       nameval("hidden", "smoothfast", "no"),
       nameval("checkbox", "controller", "yes", default="yes"),
       nameval("hidden", "controller", "no"))
