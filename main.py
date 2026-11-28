#################################################
# TNT RUN
#
# Every tile you step on starts to crack. The more
# cracks it has, the closer it is to falling. After
# 1.5 seconds it disappears into the void.
# Fall into the void and you're out.
# Be the last one standing to win!
#
# Every so often a "?" powerup appears. Whoever touches
# it starts a random event: TNT Tag, Shuffle,
# Disappearing Blocks, or Speed + Jump.
#
# Controls:
#   W A S D  = move
#   SPACE    = jump (start game / play again)
#   R        = restart
#################################################

from cmu_graphics import *
import random
import math

# ----- Window and arena sizes (easy to change) -----
WIDTH = 1200
HEIGHT = 800
TILE = 28                    # size of one tile in pixels
# The map size is picked on the Game Setup screen. applySettings()
# changes these 4 values when you pick a size.
ROWS = 24
COLS = 41
LEFT = (WIDTH - COLS * TILE) // 2    # where the arena starts on screen
TOP = 72

# Choices on the Game Setup screen: (name, columns, rows)
MAP_SIZES = [('SMALL', 29, 17), ('DEFAULT', 35, 21), ('LARGE', 41, 24)]
PLAYER_CHOICES = [2, 3, 4, 5]

# ----- Tile values -----
# 0       = fresh tile
# 1 to 45 = cracking (how many steps since someone stepped on it)
# -1      = gone
FRESH = 0
GONE = -1
CRUMBLE_TIME = 45            # 45 steps at 30 steps/sec = 1.5 seconds

# ----- Movement -----
PLAYER_SPEED = 2.8
BOT_SPEED = 2.4
JUMP_TIME = 18               # steps spent in the air
JUMP_COOLDOWN = 20           # steps before you can jump again
FALL_TIME = 20               # length of the falling animation

# ----- Spawning -----
EDGE_MARGIN = 5              # don't spawn within 5 tiles of the edge
SPAWN_GAP = 8                # runners spawn at least 8 tiles apart

# ----- Powerups and events -----
# Times are in steps (30 steps = 1 second)
POWERUP_COOLDOWN = 10 * 30   # wait this long after an event ends
POWERUP_RETRY = 5 * 30       # wait this long if nobody grabbed the powerup
POWERUP_LIFETIME = 12 * 30   # a powerup disappears if nobody grabs it
PICKUP_DISTANCE = 16         # how close (in pixels) you must get to grab it
POWERUP_MIN_GAP = 3          # spawn at least 3 tiles from every runner
POWERUP_MAX_GAP = 10         # ...but within 10 tiles of at least one

#tnt tag
TNT_TAG_TIME = 10 * 30       # time until the TNT explodes
TNT_PASS_COOLDOWN = 30       # after a pass, wait 1 second before the next
TAG_DISTANCE = 14            # half a body width: overlap this much to pass

#teleportation
TELEPORT_BANNER_TIME = 2 * 30

#vanishing blocks
WARNING_TIME = 45            # 1.5 seconds of warning before a block vanishes
WARNING_OPACITY = [35, 60, 90]   # how strong each of the 3 warning stages is
BLOCKS_PER_WAVE = 5
WAVE_DELAY = 2 * 30          # time between waves
VANISH_WAVES = 5             # event lasts about 5 waves * 2 s = 10 seconds
MIN_SAFE_TILES = 120         # stop removing blocks if fewer fresh tiles left
VANISH_SPREAD = 4            # warned tiles are at least 4 tiles apart
VANISH_PLAYER_GAP = 2        # never warn a tile within 2 tiles of a runner

#increased speed and jump boost
SPEED_MULT = 1.5
JUMP_MULT = 2.0
SPEED_EVENT_TIME = 8 * 30

BOT_GOAL_BONUS = 2           # how much bots care about powerups / the TNT
EFFECT_TIME = 20             # length of ring effects (explosion, teleport)

DIRECTIONS = [(1, 0), (-1, 0), (0, 1), (0, -1)]   # right, left, down, up

# ----- Colors -----
VOID = rgb(20, 17, 30)
HOLE = rgb(38, 30, 54)
SAND = rgb(234, 208, 150)
SAND_DARK = rgb(226, 198, 138)       # some tiles are a little darker
SAND_LINE = rgb(206, 178, 118)       # the line between tiles
SPECK_LIGHT = rgb(246, 230, 186)
SPECK_DARK = rgb(204, 172, 112)
CRACK = rgb(140, 98, 48)
ABOUT_TO_FALL = rgb(238, 176, 112)   # orange sand
SIDE_TOP = rgb(200, 164, 100)        # the side of a tile above a hole
SIDE_BOTTOM = rgb(160, 124, 72)

# ----- Cracks -----
# Each crack is a line inside a tile: (x1, y1, x2, y2), where 0 is the
# tile's left/top edge and 1 is its right/bottom edge.
# Defines the crack patterns that are drawn on each tile as it becomes
# more damaged
FEW_CRACKS = [(0.50, 0.15, 0.58, 0.38), (0.58, 0.38, 0.45, 0.58),
              (0.45, 0.58, 0.32, 0.82)]
MORE_CRACKS = [(0.58, 0.38, 0.78, 0.50), (0.45, 0.58, 0.62, 0.70),
               (0.30, 0.30, 0.50, 0.40)]
MOST_CRACKS = [(0.15, 0.20, 0.30, 0.30), (0.75, 0.12, 0.65, 0.30),
               (0.78, 0.50, 0.88, 0.72), (0.12, 0.62, 0.32, 0.55),
               (0.62, 0.70, 0.70, 0.88)]

# ----- Sand specks -----
# A dashed line with short dashes and long, uneven gaps looks like
# scattered grains of sand. Each one is (height in the tile row, color,
# dash pattern [dash, gap, dash, gap, ...]).
SPECK_LINES = [
    (6, SPECK_LIGHT, [2, 23, 2, 41, 2, 17, 2, 53]),
    (13, SPECK_DARK, [2, 37, 2, 19, 2, 61, 2, 29]),
    (21, SPECK_LIGHT, [2, 47, 2, 13, 2, 31, 2, 43]),
]

# ----- Character sprite -----
# The sprite is 14 x 17 "pixels". Each part is a rectangle:
# (column, row, width, height, which color).
# Later parts are drawn on top of earlier ones.
PIXEL = 2                    # how many screen pixels one sprite pixel is
SPRITE = [
    (3, 0, 8, 9, 'outline'),     # head outline
    (2, 8, 10, 6, 'outline'),    # body outline
    (3, 13, 8, 4, 'outline'),    # legs outline and shoes
    (4, 1, 6, 3, 'hair'),
    (4, 4, 6, 4, 'skin'),        # face
    (4, 4, 1, 2, 'hair'),        # sideburns
    (9, 4, 1, 2, 'hair'),
    (5, 5, 1, 2, 'outline'),     # eyes
    (8, 5, 1, 2, 'outline'),
    (3, 9, 8, 3, 'shirt'),
    (3, 12, 1, 1, 'skin'),       # hands
    (10, 12, 1, 1, 'skin'),
    (4, 12, 6, 2, 'pants'),
    (4, 14, 2, 2, 'pants'),      # legs
    (8, 14, 2, 2, 'pants'),
]
SKIN = rgb(242, 196, 150)
OUTLINE = rgb(32, 26, 38)
PANTS = rgb(52, 46, 84)

# ----- Landing page -----
# Big pixel letters for the title. '#' is a filled block.
LETTERS = {
    'T': ['#######',
          '#######',
          '..###..',
          '..###..',
          '..###..',
          '..###..',
          '..###..'],
    'N': ['##...##',
          '###..##',
          '####.##',
          '##.####',
          '##..###',
          '##...##',
          '##...##'],
    'R': ['######.',
          '##...##',
          '##...##',
          '######.',
          '##.##..',
          '##..##.',
          '##...##'],
    'U': ['##...##',
          '##...##',
          '##...##',
          '##...##',
          '##...##',
          '##...##',
          '.#####.'],
    '3': ['######.',
          '.....##',
          '.....##',
          '..####.',
          '.....##',
          '.....##',
          '######.'],
    '2': ['.#####.',
          '##...##',
          '.....##',
          '...###.',
          '.###...',
          '##.....',
          '#######'],
    '1': ['...##..',
          '..###..',
          '.####..',
          '...##..',
          '...##..',
          '...##..',
          '.######'],
    'Y': ['##...##',
          '##...##',
          '.##.##.',
          '..###..',
          '..###..',
          '..###..',
          '..###..'],
    'O': ['.#####.',
          '##...##',
          '##...##',
          '##...##',
          '##...##',
          '##...##',
          '.#####.'],
    'F': ['#######',
          '##.....',
          '##.....',
          '######.',
          '##.....',
          '##.....',
          '##.....'],
    'E': ['#######',
          '##.....',
          '##.....',
          '######.',
          '##.....',
          '##.....',
          '#######'],
    'L': ['##.....',
          '##.....',
          '##.....',
          '##.....',
          '##.....',
          '##.....',
          '#######'],
    'W': ['##...##',
          '##...##',
          '##...##',
          '##.#.##',
          '#######',
          '###.###',
          '##...##'],
    'I': ['######',
          '..##..',
          '..##..',
          '..##..',
          '..##..',
          '..##..',
          '######'],
    '!': ['##',
          '##',
          '##',
          '##',
          '##',
          '..',
          '##'],
    ' ': ['...',
          '...',
          '...',
          '...',
          '...',
          '...',
          '...'],
}
TITLE_BLOCK = 14             # size of one block of a title letter

# The strip of tiles at the bottom of the landing page.
# '#' = solid, 'c' = a few cracks, 'o' = about to fall, '.' = gone
LANDING_STRIP = [
    '###...co####################co...##########',
    '####..#####.###..######.#####..####...#####',
]
LANDING_LEFT = (WIDTH - len(LANDING_STRIP[0]) * TILE) // 2
LANDING_TOP = 580

# Sand blocks floating in the sky: (x, y, how far into the bob it starts)
FLOATING_BLOCKS = [(90, 110, 0), (1070, 200, 2), (190, 420, 4),
                   (980, 450, 1)]

START_BUTTON = (WIDTH / 2 - 160, 360, 320, 110)   # left, top, width, height

# ----- Game Setup screen -----
# Every box is (left, top, width, height)
PANEL = (250, 24, 700, 752)
BACK_BUTTON = (280, 48, 110, 44)
SIZE_BUTTONS = [(280, 168, 202, 76), (499, 168, 202, 76),
                (718, 168, 202, 76)]
PLAYER_BUTTONS = [(280, 300, 148, 66), (444, 300, 148, 66),
                  (608, 300, 148, 66), (772, 300, 148, 66)]
PREVIEW_BOX = (280, 418, 640, 240)
PLAY_BUTTON = (490, 702, 220, 56)
PANEL_COLOR = rgb(228, 206, 150)
BUTTON_COLOR = rgb(222, 198, 140)
BUTTON_HOVER = rgb(238, 220, 172)
BUTTON_EDGE = rgb(186, 154, 96)
SELECTED = rgb(232, 138, 40)         # orange border on the chosen button
TEXT_BROWN = rgb(92, 62, 30)

# ----- "You win" popup -----
RESULT_PANEL = (360, 24, 480, 704)    # left, top, width, height
SURVIVED_ROW = (390, 318, 420, 62)
BEST_ROW = (390, 394, 420, 62)
PLAY_AGAIN_BUTTON = (390, 486, 420, 100)
CHANGE_SETUP_BUTTON = (390, 612, 420, 86)
ROW_COLOR = rgb(206, 182, 124)
WIN_GREEN = rgb(112, 200, 92)
WIN_SHADOW = rgb(46, 112, 52)
FELL_RED = rgb(234, 86, 74)
FELL_SHADOW = rgb(150, 42, 42)
CONFETTI_COLORS = ['gold', rgb(60, 124, 226), rgb(222, 62, 72),
                   rgb(62, 170, 92), rgb(150, 92, 222), 'white']

# Extra sprite pixels for the winner: a gold crown and both arms raised.
# Same format as SPRITE: (column, row, width, height, color).
# Negative rows are above the head.
WINNER_EXTRAS = [
    (4, -3, 6, 3, 'outline'),     # crown outline
    (5, -2, 4, 2, 'gold'),        # crown
    (4, -4, 1, 2, 'gold'),        # crown points
    (6, -4, 2, 2, 'gold'),
    (9, -4, 1, 2, 'gold'),
    (1, 1, 2, 11, 'outline'),     # left arm, raised up past the head
    (11, 1, 2, 11, 'outline'),    # right arm
    (1, 1, 2, 2, 'skin'),         # hands up high
    (11, 1, 2, 2, 'skin'),
    (1, 9, 2, 2, 'shirt'),        # sleeves
    (11, 9, 2, 2, 'shirt'),
]

# What each runner looks like: (name, hair color, shirt color).
# The first one is you; the rest are bots.
RUNNER_LOOKS = [
    ('You', rgb(110, 68, 40), rgb(60, 124, 226)),
    ('Red', rgb(40, 34, 46), rgb(222, 62, 72)),
    ('Green', rgb(240, 200, 72), rgb(62, 170, 92)),
    ('Purple', rgb(222, 100, 52), rgb(150, 92, 222)),
    ('Orange', rgb(150, 100, 60), rgb(240, 150, 50)),
]


class Runner:
    def __init__(self, name, hair, shirt, x, y, isBot):
        self.name = name
        self.hair = hair
        self.shirt = shirt
        self.x = x               # position of the feet, in arena pixels
        self.y = y
        self.isBot = isBot
        self.alive = True
        self.exploded = False    # True if the TNT blew this runner up
        # Movement settings (the Speed + Jump event changes these for a bit)
        if isBot:
            self.speed = BOT_SPEED
        else:
            self.speed = PLAYER_SPEED
        self.jumpTime = JUMP_TIME
        self.jumpLift = 12       # how high the sprite is drawn when jumping
        self.fallTimer = 0       # counts up after falling
        self.jumpTimer = 0       # more than 0 means in the air
        self.jumpCooldown = 0
        self.dx, self.dy = random.choice(DIRECTIONS)   # bot direction
        self.thinkTimer = 0      # bots pick a new direction when this hits 0


# ================== MODEL ==================

def onAppStart(app):
    app.stepsPerSecond = 30
    app.bestTime = 0
    app.newBest = False          # did the last round beat the best time?
    app.confetti = []            # falling confetti on the "you win" popup
    app.stars = makeStars()
    app.frame = 0                # counts every step (used for animations)
    app.mouseX = 0               # where the mouse is (for button hovering)
    app.mouseY = 0
    # Game Setup choices
    app.mapChoice = 1            # index into MAP_SIZES (1 = DEFAULT)
    app.numPlayers = 4
    applySettings(app)
    # The two characters standing on the landing page
    app.titleRunners = [
        Runner('You', rgb(110, 68, 40), rgb(60, 124, 226),
               LANDING_LEFT + tileCenter(8), LANDING_TOP + 20, False),
        Runner('Red', rgb(40, 34, 46), rgb(222, 62, 72),
               LANDING_LEFT + tileCenter(27), LANDING_TOP + 20, True),
    ]
    newGame(app)
    # 'title', 'setup', 'countdown', 'playing', 'gameOver'
    app.state = 'title'


def applySettings(app):
    # Use the map size and player count picked on the Game Setup screen
    global ROWS, COLS, LEFT, TOP
    (name, COLS, ROWS) = MAP_SIZES[app.mapChoice]
    LEFT = (WIDTH - COLS * TILE) // 2
    # Center the arena above the controls hint at the bottom
    TOP = (HEIGHT - 40 - ROWS * TILE) // 2
    app.darkTiles = makeDarkTiles()
    # Pick spawn spots now so the preview shows where everyone will start
    app.spawnSpots = randomSpawnSpots(app.numPlayers)


def goToSetup(app):
    applySettings(app)           # new preview spawn spots every visit
    app.state = 'setup'


def newGame(app):
    # If a round is restarted mid-event, end that event properly first
    if getattr(app, 'currentEvent', None) != None:
        stopEvent(app)

    # Make the arena: a 2D list where every tile starts fresh
    app.tiles = []
    for row in range(ROWS):
        app.tiles.append([FRESH] * COLS)

    # Everyone starts on the spawn spots shown in the preview. Then new
    # random spots are picked for the next round (like "play again").
    spots = app.spawnSpots
    app.spawnSpots = randomSpawnSpots(app.numPlayers)
    app.runners = []
    for i in range(app.numPlayers):
        (name, hair, shirt) = RUNNER_LOOKS[i]
        isBot = (i != 0)
        app.runners.append(Runner(name, hair, shirt, spots[i][0],
                                  spots[i][1], isBot))
    app.player = app.runners[0]
    app.bots = app.runners[1:]

    app.keys = set()             # keys currently held down
    app.countdown = 90           # 3 seconds
    app.timeSurvived = 0         # in steps
    app.won = False

    # Powerups and events (all reset here, so nothing carries over)
    app.powerup = None           # (x, y) of the powerup, or None
    app.powerupTime = 0          # steps left before it disappears
    app.powerupCooldown = POWERUP_COOLDOWN
    app.currentEvent = None      # the event that is running, or None
    app.lastEventName = None     # so the same event doesn't happen twice
    app.effects = []             # ring effects: [x, y, age, color, size]
    app.bannerText = ''          # big event name shown when it starts
    app.bannerTime = 0

    app.state = 'countdown'


def makeDarkTiles():
    # Pick which tiles are a little darker once, so it doesn't flicker
    darkTiles = []
    for row in range(ROWS):
        darkRow = []
        for col in range(COLS):
            darkRow.append(random.random() < 0.25)
        darkTiles.append(darkRow)
    return darkTiles


def makeStars():
    stars = []
    for i in range(60):
        stars.append((random.randint(0, WIDTH), random.randint(0, HEIGHT)))
    return stars


def tileCenter(index):
    return index * TILE + TILE / 2


def randomSpawnSpots(count):
    # Pick random tiles that are at least EDGE_MARGIN tiles from the edge
    # and at least SPAWN_GAP tiles away from everyone else
    spots = []
    tries = 0
    gap = SPAWN_GAP
    while len(spots) < count:
        # If the first picks leave no room for the rest, start over.
        # On small maps with many players, let them spawn a bit closer.
        tries += 1
        if tries > 200:
            spots = []
            tries = 0
            gap = max(2, gap - 1)
        col = random.randint(EDGE_MARGIN, COLS - 1 - EDGE_MARGIN)
        row = random.randint(EDGE_MARGIN, ROWS - 1 - EDGE_MARGIN)
        tooClose = False
        for (otherCol, otherRow) in spots:
            if (abs(col - otherCol) < gap and
                    abs(row - otherRow) < gap):
                tooClose = True
        if not tooClose:
            spots.append((col, row))

    # Turn tile positions into pixel positions
    result = []
    for (col, row) in spots:
        result.append((tileCenter(col), tileCenter(row)))
    return result


def getTile(app, x, y):
    # Returns the tile value under (x, y), or GONE if off the arena
    col = int(x // TILE)
    row = int(y // TILE)
    if x < 0 or y < 0 or row >= ROWS or col >= COLS:
        return GONE
    return app.tiles[row][col]


def stepOnTile(app, runner):
    col = int(runner.x // TILE)
    row = int(runner.y // TILE)
    if getTile(app, runner.x, runner.y) == GONE:
        runner.alive = False     # fell into the void
    elif app.tiles[row][col] == FRESH:
        app.tiles[row][col] = 1  # start cracking


# ================== CONTROLLER ==================

def onKeyPress(app, key):
    key = key.lower()
    if app.state == 'title':
        if key == 'space' or key == 'enter':
            goToSetup(app)
        return
    if app.state == 'setup':
        if key == 'space' or key == 'enter':
            newGame(app)
        elif key == 'escape':
            app.state = 'title'
        return
    if app.state == 'gameOver':
        if key == 'space' or key == 'r':
            newGame(app)
        elif key == 'm':
            goToSetup(app)
        return
    if key == 'r':
        newGame(app)
        return
    app.keys.add(key)
    if key == 'space' and app.state == 'playing':
        jump(app.player)


def onKeyRelease(app, key):
    app.keys.discard(key.lower())


def jump(runner):
    if runner.alive and runner.jumpTimer == 0 and runner.jumpCooldown == 0:
        runner.jumpTimer = runner.jumpTime


def onMouseMove(app, mouseX, mouseY):
    app.mouseX = mouseX
    app.mouseY = mouseY


def onMousePress(app, mouseX, mouseY):
    if app.state == 'title':
        if isInside(mouseX, mouseY, START_BUTTON):
            goToSetup(app)
    elif app.state == 'setup':
        setupClick(app, mouseX, mouseY)
    elif app.state == 'gameOver':
        # The popup after a round has clickable buttons
        if isInside(mouseX, mouseY, PLAY_AGAIN_BUTTON):
            newGame(app)
        elif isInside(mouseX, mouseY, CHANGE_SETUP_BUTTON):
            goToSetup(app)


def setupClick(app, x, y):
    if isInside(x, y, BACK_BUTTON):
        app.state = 'title'
    elif isInside(x, y, PLAY_BUTTON):
        newGame(app)
    for i in range(len(SIZE_BUTTONS)):
        if isInside(x, y, SIZE_BUTTONS[i]) and app.mapChoice != i:
            app.mapChoice = i
            applySettings(app)
    for i in range(len(PLAYER_BUTTONS)):
        if (isInside(x, y, PLAYER_BUTTONS[i]) and
                app.numPlayers != PLAYER_CHOICES[i]):
            app.numPlayers = PLAYER_CHOICES[i]
            applySettings(app)


def isInside(x, y, box):
    (left, top, width, height) = box
    return left <= x <= left + width and top <= y <= top + height


def onStep(app):
    app.frame += 1
    if app.state == 'countdown':
        app.countdown -= 1
        if app.countdown == 0:
            app.state = 'playing'
    elif app.state == 'gameOver':
        if app.won:
            updateConfetti(app)
    elif app.state == 'playing':
        app.timeSurvived += 1
        updateTiles(app)
        for runner in app.runners:
            updateRunner(app, runner)
        updatePowerups(app)
        updateEffects(app)
        checkGameOver(app)


def updateTiles(app):
    # Every cracking tile gets one step older; old ones disappear
    for row in range(ROWS):
        for col in range(COLS):
            if app.tiles[row][col] > 0:
                app.tiles[row][col] += 1
                if app.tiles[row][col] > CRUMBLE_TIME:
                    app.tiles[row][col] = GONE


def updateRunner(app, runner):
    if not runner.alive:
        runner.fallTimer += 1
        return

    if runner.isBot:
        moveBot(app, runner)
    else:
        movePlayer(app, runner)

    # Jumping: while in the air you don't touch tiles
    if runner.jumpTimer > 0:
        runner.jumpTimer -= 1
        if runner.jumpTimer == 0:
            runner.jumpCooldown = JUMP_COOLDOWN
    else:
        if runner.jumpCooldown > 0:
            runner.jumpCooldown -= 1
        stepOnTile(app, runner)


def movePlayer(app, player):
    if 'w' in app.keys:
        player.y -= player.speed
    if 's' in app.keys:
        player.y += player.speed
    if 'a' in app.keys:
        player.x -= player.speed
    if 'd' in app.keys:
        player.x += player.speed


def checkGameOver(app):
    if not app.player.alive and app.player.fallTimer >= FALL_TIME:
        endGame(app, False)
        return
    botsLeft = 0
    for bot in app.bots:
        if bot.alive:
            botsLeft += 1
    if app.player.alive and botsLeft == 0:
        endGame(app, True)


def endGame(app, won):
    app.won = won
    app.state = 'gameOver'
    # Clean up any event and powerup so nothing keeps running
    stopEvent(app)
    app.powerup = None
    app.newBest = app.timeSurvived > app.bestTime
    app.bestTime = max(app.bestTime, app.timeSurvived)
    if won:
        app.confetti = makeConfetti()


def makeConfetti():
    # Each piece is [x, y, falling speed, color]
    pieces = []
    for i in range(70):
        pieces.append([random.randint(0, WIDTH), random.randint(0, HEIGHT),
                       random.uniform(1, 3), random.choice(CONFETTI_COLORS)])
    return pieces


def updateConfetti(app):
    for piece in app.confetti:
        piece[1] += piece[2]                 # fall down
        if piece[1] > HEIGHT:
            piece[1] = -10                   # start again at the top
            piece[0] = random.randint(0, WIDTH)


# ----- Bots -----
# A bot walks straight. If the tile in front of it is not fresh
# (or every so often), it looks in all 4 directions and picks
# the one with the most fresh tiles in a row.

def freshTilesAhead(app, x, y, dx, dy):
    count = 0
    for i in range(1, 6):
        nextX = x + dx * TILE * i
        nextY = y + dy * TILE * i
        if getTile(app, nextX, nextY) == FRESH and not isWarned(app, nextX,
                                                                nextY):
            count += 1
        else:
            break
    return count


def moveBot(app, bot):
    if bot.jumpTimer == 0:
        bot.thinkTimer -= 1
        if (bot.thinkTimer <= 0 or
                freshTilesAhead(app, bot.x, bot.y, bot.dx, bot.dy) == 0):
            pickBotDirection(app, bot)
            if getBotGoal(app, bot) == None:
                bot.thinkTimer = random.randint(10, 30)
            else:
                bot.thinkTimer = random.randint(4, 10)   # chasing: think fast
    bot.x += bot.dx * bot.speed
    bot.y += bot.dy * bot.speed


def getBotGoal(app, bot):
    # Returns (x, y, 1) to go toward a spot, (x, y, -1) to run away from
    # it, or None if the bot has nothing special to do
    event = app.currentEvent
    if isinstance(event, TntTagEvent):
        if event.holder is bot:
            target = closestRunner(app, bot)     # chase someone
            if target != None:
                return (target.x, target.y, 1)
        elif distance(bot.x, bot.y, event.holder.x,
                      event.holder.y) < 8 * TILE:
            return (event.holder.x, event.holder.y, -1)   # run away
    elif app.powerup != None:
        (px, py) = app.powerup
        if distance(bot.x, bot.y, px, py) < 12 * TILE:
            return (px, py, 1)
    return None


def pickBotDirection(app, bot):
    goal = getBotGoal(app, bot)
    bestScore = -1
    bestCount = 0
    for (dx, dy) in DIRECTIONS:
        count = freshTilesAhead(app, bot.x, bot.y, dx, dy)
        score = count + random.random()      # randomness breaks ties
        # Prefer the direction toward (or away from) the goal, but only
        # if it's safe to walk that way
        if goal != None and count > 0:
            (goalX, goalY, sign) = goal
            if dx * (goalX - bot.x) + dy * (goalY - bot.y) > 0:
                score += sign * BOT_GOAL_BONUS
            else:
                score -= sign * BOT_GOAL_BONUS
        if score > bestScore:
            bestScore = score
            bestCount = count
            bot.dx, bot.dy = dx, dy

    # Trapped? Jump toward a fresh tile where the jump would land
    if bestCount == 0:
        jumpDistance = bot.jumpTime * bot.speed
        for (dx, dy) in DIRECTIONS:
            if getTile(app, bot.x + dx * jumpDistance,
                       bot.y + dy * jumpDistance) == FRESH:
                bot.dx, bot.dy = dx, dy
                jump(bot)
                return


# ================== POWERUPS AND EVENTS ==================
# Only one powerup or event exists at a time:
#
#   wait (cooldown) -> powerup spawns -> someone grabs it
#   -> random event starts -> event runs -> event stops (cleanup)
#   -> wait 15 seconds -> next powerup ...
#
# Every event is a class with the same 4 methods, so adding a new
# event just means writing a new class and adding it to EVENT_TYPES.

def distance(x1, y1, x2, y2):
    return ((x1 - x2) ** 2 + (y1 - y2) ** 2) ** 0.5


def aliveRunners(app):
    result = []
    for runner in app.runners:
        if runner.alive:
            result.append(runner)
    return result


def closestRunner(app, runner):
    best = None
    for other in aliveRunners(app):
        if other is not runner:
            if best == None or (distance(runner.x, runner.y, other.x, other.y)
                                < distance(runner.x, runner.y, best.x, best.y)):
                best = other
    return best


def addEffect(app, x, y, color, size):
    # An expanding ring, used for explosions, teleports, and pickups
    app.effects.append([x, y, 0, color, size])


class TntRunEvent:
    # The base class. Each event changes these methods.
    name = 'Event'
    minRunners = 1            # how many alive runners the event needs

    def __init__(self):
        self.done = False     # set to True when the event is finished

    def start(self, app):     # called once when the event begins
        pass

    def step(self, app):      # called every step while it runs
        pass

    def stop(self, app):      # called once at the end: undo everything
        pass

    def draw(self, app):      # extra drawing on the arena
        pass

    def status(self, app):    # text shown in the top bar
        return self.name


class TntTagEvent(TntRunEvent):
    name = 'TNT TAG'
    minRunners = 2

    def start(self, app):
        self.holder = random.choice(aliveRunners(app))
        self.timeLeft = TNT_TAG_TIME
        self.passCooldown = 0
        self.noPassBack = None    # the runner who just passed the TNT

    def step(self, app):
        alive = aliveRunners(app)
        if len(alive) < 2:
            self.done = True      # nobody to pass to, so just end quietly
            return

        # If the holder fell into the void, give the TNT to someone else
        if not self.holder.alive:
            self.holder = random.choice(alive)
            self.noPassBack = None

        self.timeLeft -= 1
        if self.passCooldown > 0:
            self.passCooldown -= 1

        # Once the last holder walks away, they can be tagged again
        if (self.noPassBack != None and
                distance(self.holder.x, self.holder.y, self.noPassBack.x,
                         self.noPassBack.y) > 2 * TAG_DISTANCE):
            self.noPassBack = None

        if self.passCooldown == 0 and self.holder.jumpTimer == 0:
            self.tryToPass(app, alive)

        if self.timeLeft <= 0:
            self.explode(app)

    def tryToPass(self, app, alive):
        # Pass to the first runner whose body overlaps the holder's by
        # about half. Jumping runners can't be tagged (jump to dodge!).
        for other in alive:
            if (other is not self.holder and other is not self.noPassBack
                    and other.jumpTimer == 0 and
                    distance(self.holder.x, self.holder.y, other.x,
                             other.y) < TAG_DISTANCE):
                self.noPassBack = self.holder
                self.holder = other
                self.passCooldown = TNT_PASS_COOLDOWN
                addEffect(app, other.x, other.y, 'red', 30)
                return        # only one runner gets it per step

    def explode(self, app):
        self.holder.alive = False
        self.holder.exploded = True
        self.holder.fallTimer = 0
        addEffect(app, self.holder.x, self.holder.y, 'orangeRed', 70)
        addEffect(app, self.holder.x, self.holder.y, 'gold', 45)
        self.done = True

    def stop(self, app):
        self.holder = None    # the TNT is only stored here, so it's gone

    def status(self, app):
        seconds = (self.timeLeft + 29) // 30
        return f'TNT TAG: {self.holder.name} has it! {seconds}s'


class TeleportEvent(TntRunEvent):
    name = 'SHUFFLE'
    minRunners = 2

    def start(self, app):
        runners = aliveRunners(app)
        spots = []
        for runner in runners:
            spots.append(safeSpot(app, runner.x, runner.y, spots))

        # Shuffle until nobody gets their own spot back (a "derangement").
        # Every spot is still used exactly once.
        order = list(range(len(runners)))
        while True:
            random.shuffle(order)
            if all(order[i] != i for i in range(len(order))):
                break

        for i in range(len(runners)):
            runner = runners[i]
            addEffect(app, runner.x, runner.y, 'mediumPurple', 30)
            (runner.x, runner.y) = spots[order[i]]
            runner.thinkTimer = 0      # bots look around after landing
            addEffect(app, runner.x, runner.y, 'violet', 30)
        self.timeLeft = TELEPORT_BANNER_TIME

    def step(self, app):
        self.timeLeft -= 1
        if self.timeLeft <= 0:
            self.done = True


def safeSpot(app, x, y, taken):
    # A runner might be over a hole (mid-jump) or on a tile that's about
    # to fall. If so, use the closest fresh tile nobody else is using.
    value = getTile(app, x, y)
    if value != GONE and value <= CRUMBLE_TIME // 3:
        return (x, y)
    col = int(x // TILE)
    row = int(y // TILE)
    for size in range(1, max(ROWS, COLS)):
        for r in range(row - size, row + size + 1):
            for c in range(col - size, col + size + 1):
                if (0 <= r < ROWS and 0 <= c < COLS and
                        app.tiles[r][c] == FRESH and
                        (tileCenter(c), tileCenter(r)) not in taken):
                    return (tileCenter(c), tileCenter(r))
    return (x, y)


class VanishingBlocksEvent(TntRunEvent):
    name = 'VANISHING BLOCKS'

    def start(self, app):
        self.warned = {}            # (row, col) -> steps since warning
        self.wavesLeft = VANISH_WAVES
        self.waveTimer = 0

    def step(self, app):
        self.waveTimer -= 1
        if self.waveTimer <= 0 and self.wavesLeft > 0:
            self.warnNewTiles(app)
            self.wavesLeft -= 1
            self.waveTimer = WAVE_DELAY

        # Age every warned tile; after 1.5 seconds it disappears
        for (row, col) in list(self.warned):
            self.warned[(row, col)] += 1
            if self.warned[(row, col)] >= WARNING_TIME:
                app.tiles[row][col] = GONE
                del self.warned[(row, col)]

        if self.wavesLeft == 0 and len(self.warned) == 0:
            self.done = True

    def warnNewTiles(self, app):
        freshTiles = []
        for row in range(ROWS):
            for col in range(COLS):
                if app.tiles[row][col] == FRESH:
                    freshTiles.append((row, col))
        if len(freshTiles) < MIN_SAFE_TILES:
            return                  # the map is small enough already

        random.shuffle(freshTiles)
        picked = 0
        for (row, col) in freshTiles:
            if picked == BLOCKS_PER_WAVE:
                break
            if self.isFairTile(app, row, col):
                self.warned[(row, col)] = 0
                picked += 1

    def isFairTile(self, app, row, col):
        # Not right next to a runner...
        for runner in aliveRunners(app):
            if (abs(int(runner.y // TILE) - row) <= VANISH_PLAYER_GAP and
                    abs(int(runner.x // TILE) - col) <= VANISH_PLAYER_GAP):
                return False
        # ...and spread out, so no big holes appear at once
        for (otherRow, otherCol) in self.warned:
            if (abs(otherRow - row) < VANISH_SPREAD and
                    abs(otherCol - col) < VANISH_SPREAD):
                return False
        return True

    def stop(self, app):
        self.warned = {}            # unfinished warnings just go away

    def draw(self, app):
        for (row, col) in self.warned:
            # 3 warning stages, each one more solid than the last
            stage = self.warned[(row, col)] * 3 // WARNING_TIME
            x = LEFT + col * TILE
            y = TOP + row * TILE
            drawRect(x, y, TILE, TILE, fill='red',
                     opacity=WARNING_OPACITY[stage])
            drawRect(x + 2, y + 2, TILE - 4, TILE - 4, fill=None,
                     border='white', borderWidth=2,
                     opacity=WARNING_OPACITY[stage])

    def status(self, app):
        return f'VANISHING BLOCKS! ({self.wavesLeft} waves left)'


def isWarned(app, x, y):
    # Is this spot marked to vanish? (bots use this to avoid it)
    event = app.currentEvent
    if not isinstance(event, VanishingBlocksEvent):
        return False
    return (int(y // TILE), int(x // TILE)) in event.warned


class SpeedJumpEvent(TntRunEvent):
    name = 'SPEED + JUMP'

    def start(self, app):
        self.timeLeft = SPEED_EVENT_TIME
        self.original = {}          # runner -> (speed, jumpTime, jumpLift)
        for runner in aliveRunners(app):
            self.original[runner] = (runner.speed, runner.jumpTime,
                                     runner.jumpLift)
            runner.speed *= SPEED_MULT
            # Jump distance = air time * speed. Speed already went up
            # 1.5x, so the air time only needs to go up enough to make the
            # total distance 2x (about 2 tiles farther than before).
            runner.jumpTime = int(runner.jumpTime * JUMP_MULT / SPEED_MULT)
            runner.jumpLift *= JUMP_MULT

    def step(self, app):
        self.timeLeft -= 1
        if self.timeLeft <= 0:
            self.done = True

    def stop(self, app):
        # Put everyone's normal movement back
        for runner in self.original:
            (runner.speed, runner.jumpTime, runner.jumpLift) = \
                self.original[runner]
        self.original = {}

    def draw(self, app):
        for runner in self.original:
            if runner.alive:
                drawOval(LEFT + runner.x, TOP + runner.y + 2, 34, 12,
                         fill='cyan', opacity=35)

    def status(self, app):
        return f'SPEED + JUMP! {(self.timeLeft + 29) // 30}s'


EVENT_TYPES = [TntTagEvent, TeleportEvent, VanishingBlocksEvent,
               SpeedJumpEvent]


def updatePowerups(app):
    # The "event manager": runs every step while the game is playing
    if app.currentEvent != None:
        app.currentEvent.step(app)
        if app.currentEvent.done:
            stopEvent(app)
        return

    if app.powerup == None:
        app.powerupCooldown -= 1
        if app.powerupCooldown <= 0:
            spawnPowerup(app)
        return

    # A powerup is on the map: did it expire or fall away?
    (px, py) = app.powerup
    app.powerupTime -= 1
    if app.powerupTime <= 0 or getTile(app, px, py) == GONE:
        app.powerup = None
        app.powerupCooldown = POWERUP_RETRY
        return

    # Did someone grab it?
    for runner in aliveRunners(app):
        if distance(runner.x, runner.y, px, py) < PICKUP_DISTANCE:
            app.powerup = None
            addEffect(app, px, py, 'gold', 35)
            startRandomEvent(app)
            return


def spawnPowerup(app):
    # Good spots: fresh tiles with fresh neighbors (so you can walk to
    # them), not too close to anyone but close enough to reach
    goodSpots = []
    runners = aliveRunners(app)
    for row in range(1, ROWS - 1):
        for col in range(1, COLS - 1):
            if app.tiles[row][col] != FRESH:
                continue
            freshNeighbors = 0
            for (dx, dy) in DIRECTIONS:
                if app.tiles[row + dy][col + dx] == FRESH:
                    freshNeighbors += 1
            if freshNeighbors < 3:
                continue
            x = tileCenter(col)
            y = tileCenter(row)
            closest = None
            for runner in runners:
                d = distance(x, y, runner.x, runner.y) / TILE
                if closest == None or d < closest:
                    closest = d
            if (closest != None and
                    POWERUP_MIN_GAP <= closest <= POWERUP_MAX_GAP):
                goodSpots.append((x, y))

    if len(goodSpots) == 0:
        app.powerupCooldown = POWERUP_RETRY   # try again a bit later
        return
    app.powerup = random.choice(goodSpots)
    app.powerupTime = POWERUP_LIFETIME


def startRandomEvent(app):
    # Pick an event that can run right now, and not the same one as last
    # time (unless it's the only choice)
    choices = []
    for eventType in EVENT_TYPES:
        if (eventType.minRunners <= len(aliveRunners(app)) and
                eventType.name != app.lastEventName):
            choices.append(eventType)
    if len(choices) == 0:
        app.powerupCooldown = POWERUP_COOLDOWN
        return
    event = random.choice(choices)()
    app.currentEvent = event
    app.lastEventName = event.name
    app.bannerText = event.name
    app.bannerTime = 60
    event.start(app)


def stopEvent(app):
    # Always the single place an event ends, so cleanup always happens
    if app.currentEvent != None:
        app.currentEvent.stop(app)
        app.currentEvent = None
    app.powerupCooldown = POWERUP_COOLDOWN


def updateEffects(app):
    if app.bannerTime > 0:
        app.bannerTime -= 1
    for effect in app.effects:
        effect[2] += 1                      # age
    newEffects = []
    for effect in app.effects:
        if effect[2] < EFFECT_TIME:
            newEffects.append(effect)
    app.effects = newEffects


# ================== VIEW ==================

def redrawAll(app):
    drawRect(0, 0, WIDTH, HEIGHT, fill=VOID)
    for (x, y) in app.stars:
        drawRect(x, y, 2, 2, fill='white', opacity=30)
    if app.state == 'title':
        drawLandingPage(app)
        return
    if app.state == 'setup':
        drawSetupScreen(app)
        return
    drawArena(app)
    if app.currentEvent != None:
        app.currentEvent.draw(app)
    drawPowerup(app)
    # Bots first, then you last so you're always drawn on top
    for bot in app.bots:
        drawRunner(bot)
    drawRunner(app.player)
    drawTnt(app)
    drawEffects(app)
    drawBanner(app)
    drawLabel('W A S D = move     SPACE = jump     R = restart',
              WIDTH / 2, HEIGHT - 18, size=13, fill='white', opacity=50)

    if app.state == 'countdown':
        drawCountdown(app)
    elif app.state == 'gameOver':
        drawGameOver(app)


def drawArena(app):
    # One big sand rectangle is the default floor
    drawRect(LEFT, TOP, COLS * TILE, ROWS * TILE, fill=SAND)

    # Some tiles are a slightly darker shade of sand
    for row in range(ROWS):
        for col in range(COLS):
            if app.darkTiles[row][col] and app.tiles[row][col] != GONE:
                drawRect(LEFT + col * TILE, TOP + row * TILE, TILE, TILE,
                         fill=SAND_DARK)

    # Sand specks: a few dashed lines across each row of tiles.
    # Each row starts at a different spot so the rows don't look the same.
    for row in range(ROWS):
        shift = (row * 11) % 20
        for (height, color, pattern) in SPECK_LINES:
            y = TOP + row * TILE + height
            drawLine(LEFT + shift, y, LEFT + COLS * TILE, y, fill=color,
                     lineWidth=2, dashes=pattern)

    # Lines between tiles
    for col in range(COLS + 1):
        x = LEFT + col * TILE
        drawLine(x, TOP, x, TOP + ROWS * TILE, fill=SAND_LINE)
    for row in range(ROWS + 1):
        y = TOP + row * TILE
        drawLine(LEFT, y, LEFT + COLS * TILE, y, fill=SAND_LINE)

    # Holes and cracks go on top (holes cover the specks and lines)
    for row in range(ROWS):
        for col in range(COLS):
            x = LEFT + col * TILE
            y = TOP + row * TILE
            value = app.tiles[row][col]
            if value == GONE:
                drawRect(x, y, TILE, TILE, fill=HOLE)
            elif value > 0:
                drawCracks(x, y, value)

    # The side of a tile shows when there's a hole (or the void) below it
    for row in range(ROWS):
        for col in range(COLS):
            if app.tiles[row][col] == GONE:
                continue
            if row == ROWS - 1 or app.tiles[row + 1][col] == GONE:
                drawTileSide(LEFT + col * TILE, TOP + (row + 1) * TILE)


def drawCracks(x, y, value):
    # The older the tile, the more cracks it has
    if value <= 15:
        cracks = FEW_CRACKS
    elif value <= 30:
        cracks = FEW_CRACKS + MORE_CRACKS
    else:
        # About to fall: the tile shrinks, turns orange, and is full
        # of cracks, with the dark hole showing around it
        drawRect(x, y, TILE, TILE, fill=HOLE)
        drawRect(x + 3, y + 3, TILE - 6, TILE - 6, fill=ABOUT_TO_FALL)
        cracks = FEW_CRACKS + MORE_CRACKS + MOST_CRACKS

    for (x1, y1, x2, y2) in cracks:
        drawLine(x + x1 * TILE, y + y1 * TILE, x + x2 * TILE, y + y2 * TILE,
                 fill=CRACK, lineWidth=2)


def drawTileSide(x, y):
    # Two stripes, like the side of a block of sandstone
    drawRect(x, y, TILE, 4, fill=SIDE_TOP)
    drawRect(x, y + 4, TILE, 4, fill=SIDE_BOTTOM)


def drawRunner(runner):
    x = LEFT + runner.x
    y = TOP + runner.y

    if not runner.alive:
        # Shrink and fade away while falling (exploded runners are just
        # gone; the explosion effect covers them)
        shrink = 1 - runner.fallTimer / FALL_TIME
        if shrink > 0.1 and not runner.exploded:
            drawSprite(runner, x, y, PIXEL * shrink, 60)
        return

    lift = 0
    if runner.jumpTimer > 0:
        lift = runner.jumpLift            # draw higher while jumping

    # Shadow on the floor (stays on the floor while jumping)
    drawOval(x, y + 2, 24, 8, fill='black', opacity=25)
    drawSprite(runner, x, y - lift, PIXEL, 100)

    if not runner.isBot:
        drawYouTag(x, y - lift - 17 * PIXEL - 14)


def drawSprite(runner, x, y, pixel, opacity):
    # (x, y) is where the feet are; the sprite is 14 pixels wide
    left = x - 7 * pixel
    top = y - 17 * pixel
    colors = {'outline': OUTLINE, 'skin': SKIN, 'pants': PANTS,
              'hair': runner.hair, 'shirt': runner.shirt}
    for (col, row, w, h, colorName) in SPRITE:
        drawRect(left + col * pixel, top + row * pixel, w * pixel, h * pixel,
                 fill=colors[colorName], opacity=opacity)


def drawYouTag(x, y):
    # Gold "YOU" name tag floating above your head, with a little pointer
    drawRect(x - 22, y - 11, 44, 22, fill='gold', border=OUTLINE,
             borderWidth=2)
    drawLabel('YOU', x, y, size=14, bold=True, fill=OUTLINE)
    drawPolygon(x - 6, y + 11, x + 6, y + 11, x, y + 18,
                fill='gold', border=OUTLINE, borderWidth=2)


def drawPowerup(app):
    if app.powerup == None:
        return
    (px, py) = app.powerup
    x = LEFT + px
    y = TOP + py - 6
    # A gold "?" block that blinks when it's about to disappear
    if app.powerupTime < 3 * 30 and (app.powerupTime // 5) % 2 == 0:
        return
    drawRect(x - 11, y - 11, 22, 22, fill='gold', border=OUTLINE,
             borderWidth=2)
    drawLabel('?', x, y, size=18, bold=True, fill=OUTLINE)


def drawTnt(app):
    # A TNT block floats over whoever has it, with the seconds left
    event = app.currentEvent
    if not isinstance(event, TntTagEvent) or event.holder == None:
        return
    holder = event.holder
    if not holder.alive:
        return
    x = LEFT + holder.x
    y = TOP + holder.y
    if holder.jumpTimer > 0:
        y -= holder.jumpLift
    top = y - 17 * PIXEL
    if not holder.isBot:
        top -= 34                          # go above the "YOU" tag

    # Red glow that blinks, and blinks faster in the last 3 seconds
    if event.timeLeft < 3 * 30:
        blinkSpeed = 3
    else:
        blinkSpeed = 8
    if (event.timeLeft // blinkSpeed) % 2 == 0:
        drawCircle(x, y - 17, 24, fill='red', opacity=30)

    drawRect(x - 12, top - 30, 24, 20, fill='red', border=OUTLINE,
             borderWidth=2)
    drawRect(x - 12, top - 24, 24, 8, fill='white')
    drawLabel('TNT', x, top - 20, size=8, bold=True, fill=OUTLINE)
    seconds = (event.timeLeft + 29) // 30
    drawLabel(seconds, x, top - 42, size=16, bold=True, fill='white',
              border=OUTLINE, borderWidth=1)


def drawEffects(app):
    # Rings that grow and fade
    for (x, y, age, color, size) in app.effects:
        progress = age / EFFECT_TIME
        drawCircle(LEFT + x, TOP + y - 10, 4 + size * progress, fill=None,
                   border=color, borderWidth=4,
                   opacity=int(100 * (1 - progress)))


def drawBanner(app):
    if app.bannerTime > 0 and app.state == 'playing':
        drawLabel(app.bannerText, WIDTH / 2, TOP + 70, size=48, bold=True,
                  fill='gold', border=OUTLINE, borderWidth=2,
                  opacity=min(100, app.bannerTime * 4))


def drawLandingPage(app):
    # Floating sand blocks bob gently, each a little out of step
    for (x, y, phase) in FLOATING_BLOCKS:
        bob = 6 * math.sin(app.frame / 15 + phase)
        drawFloatingBlock(x, y + bob)

    # The title moves up and down
    titleBob = 10 * math.sin(app.frame / 10)
    drawPixelTitle('TNT RUN', WIDTH / 2, 110 + titleBob)

    drawLabel('LAST ONE STANDING WINS', WIDTH / 2, 290, size=22, bold=True,
              fill=SAND, font='monospace')

    # START button (lights up when the mouse is over it)
    (left, top, width, height) = START_BUTTON
    if isInside(app.mouseX, app.mouseY, START_BUTTON):
        fill = rgb(56, 46, 70)
    else:
        fill = VOID
    drawRect(left, top, width, height, fill=fill, border=SAND,
             borderWidth=5)
    drawLabel('Continue!', WIDTH / 2, top + height / 2, size=40, bold=True,
              fill='white', font='monospace')
    drawLabel('click CONTINUE or press SPACE', WIDTH / 2, top + height + 24,
              size=13, fill='white', opacity=40, font='monospace')

    drawLandingStrip()
    for runner in app.titleRunners:
        drawOval(runner.x, runner.y + 2, 24, 8, fill='black', opacity=25)
        drawSprite(runner, runner.x, runner.y, PIXEL, 100)

    drawLabel('v0.1', WIDTH / 2, HEIGHT - 50, size=18, bold=True,
              fill=SIDE_BOTTOM, font='monospace')


def drawSetupScreen(app):
    # Sand-colored panel with a darker side, like a big tile
    (left, top, width, height) = PANEL
    drawRect(left, top + 8, width, height, fill=SIDE_BOTTOM)
    drawRect(left, top, width, height, fill=PANEL_COLOR, border=SIDE_TOP,
             borderWidth=4)

    # Header
    drawButton(app, BACK_BUTTON, '< BACK', '', False, 15)
    drawLabel('GAME SETUP', WIDTH / 2 + 40, 70, size=30, bold=True,
              fill=TEXT_BROWN, font='monospace')
    drawLine(280, 116, 920, 116, fill=SIDE_TOP, lineWidth=4)

    # Map size buttons
    drawSectionLabel('MAP SIZE', 146)
    for i in range(len(MAP_SIZES)):
        (name, cols, rows) = MAP_SIZES[i]
        drawButton(app, SIZE_BUTTONS[i], name, f'{cols} x {rows}',
                   app.mapChoice == i, 20)

    # Player count buttons
    drawSectionLabel('PLAYERS', 278)
    for i in range(len(PLAYER_CHOICES)):
        drawButton(app, PLAYER_BUTTONS[i], str(PLAYER_CHOICES[i]), '',
                   app.numPlayers == PLAYER_CHOICES[i], 30)

    # Preview of the map and where everyone spawns
    drawSectionLabel('PREVIEW', 396)
    drawMapPreview(app)
    drawLabel(f'{COLS} x {ROWS} TILES / {app.numPlayers} PLAYERS',
              WIDTH / 2, 680, size=16, bold=True, fill=TEXT_BROWN,
              font='monospace')

    drawButton(app, PLAY_BUTTON, 'PLAY', '', False, 28)


def drawSectionLabel(text, y):
    drawLabel(text, 280, y, size=16, bold=True, fill=TEXT_BROWN,
              align='left', font='monospace')


def drawButton(app, box, text, subText, selected, textSize):
    # A raised sand button. The chosen one gets an orange border.
    (left, top, width, height) = box
    drawRect(left, top + 6, width, height, fill=OUTLINE)     # shadow
    if isInside(app.mouseX, app.mouseY, box):
        fill = BUTTON_HOVER
    else:
        fill = BUTTON_COLOR
    if selected:
        drawRect(left, top, width, height, fill=BUTTON_HOVER,
                 border=SELECTED, borderWidth=4)
    else:
        drawRect(left, top, width, height, fill=fill, border=BUTTON_EDGE,
                 borderWidth=2)

    centerX = left + width / 2
    if subText == '':
        drawLabel(text, centerX, top + height / 2, size=textSize,
                  bold=True, fill=TEXT_BROWN, font='monospace')
    else:
        drawLabel(text, centerX, top + height / 2 - 12, size=textSize,
                  bold=True, fill=TEXT_BROWN, font='monospace')
        drawLabel(subText, centerX, top + height / 2 + 14, size=15,
                  fill=TEXT_BROWN, font='monospace')


def drawMapPreview(app):
    (left, top, width, height) = PREVIEW_BOX
    drawRect(left, top, width, height, fill=VOID)

    # Make each preview tile as big as fits inside the box
    cell = min((width - 40) / COLS, (height - 40) / ROWS)
    mapLeft = left + (width - COLS * cell) / 2
    mapTop = top + (height - ROWS * cell) / 2 - 3
    drawRect(mapLeft, mapTop, COLS * cell, ROWS * cell, fill=SAND)
    for col in range(COLS + 1):
        x = mapLeft + col * cell
        drawLine(x, mapTop, x, mapTop + ROWS * cell, fill=SAND_LINE)
    for row in range(ROWS + 1):
        y = mapTop + row * cell
        drawLine(mapLeft, y, mapLeft + COLS * cell, y, fill=SAND_LINE)
    drawRect(mapLeft, mapTop + ROWS * cell, COLS * cell, 6,
             fill=SIDE_BOTTOM)

    # A colored square where each runner will spawn
    for i in range(app.numPlayers):
        (x, y) = app.spawnSpots[i]
        col = int(x // TILE)
        row = int(y // TILE)
        (name, hair, shirt) = RUNNER_LOOKS[i]
        squareX = mapLeft + col * cell - 2
        squareY = mapTop + row * cell - 2
        drawRect(squareX, squareY, cell + 4, cell + 4, fill=shirt,
                 border=OUTLINE, borderWidth=2)
        if i == 0:
            # You get a white dot in your square
            drawRect(squareX + cell / 2, squareY + cell / 2, 4, 4,
                     fill='white')


def drawPixelTitle(text, centerX, top):
    # Each letter is 5 blocks wide, with a 1 block gap between letters
    totalWidth = 0
    for letter in text:
        totalWidth += (len(LETTERS[letter][0]) + 1) * TITLE_BLOCK
    totalWidth -= TITLE_BLOCK
    x = centerX - totalWidth / 2

    for letter in text:
        rows = LETTERS[letter]
        for row in range(len(rows)):
            for col in range(len(rows[row])):
                if rows[row][col] == '#':
                    blockX = x + col * TITLE_BLOCK
                    blockY = top + row * TITLE_BLOCK
                    # Darker copy underneath makes the letters look 3D
                    drawRect(blockX, blockY + 6, TITLE_BLOCK, TITLE_BLOCK,
                             fill=SIDE_BOTTOM)
                    drawRect(blockX, blockY, TITLE_BLOCK, TITLE_BLOCK,
                             fill=SAND)
        x += (len(rows[0]) + 1) * TITLE_BLOCK


def drawOutlinedPixelText(text, centerX, top, block, color, shadow):
    # Like the title, but any size and color, with a black outline.
    # First find where every block goes...
    totalWidth = 0
    for letter in text:
        totalWidth += (len(LETTERS[letter][0]) + 1) * block
    totalWidth -= block
    x = centerX - totalWidth / 2
    blocks = []
    for letter in text:
        rows = LETTERS[letter]
        for row in range(len(rows)):
            for col in range(len(rows[row])):
                if rows[row][col] == '#':
                    blocks.append((x + col * block, top + row * block))
        x += (len(rows[0]) + 1) * block

    # ...then draw in 3 layers: outline, 3D shadow, and the letters
    depth = block / 2
    for (bx, by) in blocks:
        drawRect(bx - 3, by - 3, block + 6, block + depth + 6, fill=OUTLINE)
    for (bx, by) in blocks:
        drawRect(bx, by + depth, block, block, fill=shadow)
    for (bx, by) in blocks:
        drawRect(bx, by, block, block, fill=color)


def drawCountdown(app):
    # Dim the arena a little so the number stands out
    drawRect(LEFT, TOP, COLS * TILE, ROWS * TILE, fill='black', opacity=35)

    number = str((app.countdown + 29) // 30)       # '3', '2', or '1'
    # Each number "pops": it starts big and shrinks a bit over its second
    progress = (app.countdown % 30) / 30           # 1 at the start, 0 at end
    block = 22 + 8 * progress
    centerY = TOP + ROWS * TILE / 2
    drawTileDigit(number, WIDTH / 2, centerY, block)

    drawLabel('GET READY', WIDTH / 2, centerY + 150, size=24, bold=True,
              fill=SAND, font='monospace', border=OUTLINE, borderWidth=1)


def drawTileDigit(digit, centerX, centerY, block):
    # Draws a 7 x 7 pixel digit where every pixel is a little sand tile
    # with a black border and a sandstone side, like the arena tiles
    rows = LETTERS[digit]
    left = centerX - len(rows[0]) * block / 2
    top = centerY - len(rows) * block / 2
    side = block / 4                               # height of the side
    for row in range(len(rows)):
        for col in range(len(rows[row])):
            if rows[row][col] == '#':
                x = left + col * block
                y = top + row * block
                drawRect(x, y + side, block, block, fill=SIDE_BOTTOM,
                         border=OUTLINE, borderWidth=2)
                drawRect(x, y, block, block, fill=SAND, border=OUTLINE,
                         borderWidth=2)
                drawRect(x + block * 0.25, y + block * 0.3, 2, 2,
                         fill=SPECK_DARK)


def drawFloatingBlock(x, y):
    size = 40
    drawRect(x, y, size, size, fill=SAND)
    drawRect(x + 8, y + 10, 2, 2, fill=SPECK_LIGHT)
    drawRect(x + 26, y + 24, 2, 2, fill=SPECK_DARK)
    drawRect(x, y + size, size, 5, fill=SIDE_TOP)
    drawRect(x, y + size + 5, size, 5, fill=SIDE_BOTTOM)


def drawLandingStrip():
    # A dark band behind the strip shows where the missing tiles were
    width = len(LANDING_STRIP[0]) * TILE
    drawRect(LANDING_LEFT, LANDING_TOP, width, len(LANDING_STRIP) * TILE,
             fill=HOLE)

    # Same crack drawing as the real game (by pretending the tile is
    # 10, 20, or 40 steps old)
    crackAge = {'c': 10, 'k': 20, 'o': 40}
    for row in range(len(LANDING_STRIP)):
        for col in range(len(LANDING_STRIP[row])):
            tile = LANDING_STRIP[row][col]
            if tile == '.':
                continue
            x = LANDING_LEFT + col * TILE
            y = LANDING_TOP + row * TILE
            if tile != 'o':
                drawRect(x, y, TILE, TILE, fill=SAND, border=SAND_LINE)
            if tile in crackAge:
                drawCracks(x, y, crackAge[tile])
            # Show the tile's side if nothing is below it
            isLastRow = (row == len(LANDING_STRIP) - 1)
            if isLastRow or LANDING_STRIP[row + 1][col] == '.':
                drawTileSide(x, y + TILE)


def drawResultPopup(app):
    # The popup after a round. Winning and falling share the same panel,
    # rows, and buttons; only the picture and the title change.
    drawRect(0, 0, WIDTH, HEIGHT, fill='black', opacity=40)
    if app.won:
        # Confetti falls behind the popup, over the dimmed game
        for (x, y, speed, color) in app.confetti:
            drawRect(x, y, 5, 5, fill=color)

    # Sand panel with a thick black border
    (left, top, width, height) = RESULT_PANEL
    drawRect(left - 6, top - 6, width + 12, height + 12, fill=OUTLINE)
    drawRect(left, top, width, height, fill=PANEL_COLOR, border=SPECK_LIGHT,
             borderWidth=4)

    cx = WIDTH / 2
    if app.won:
        drawWinnerTile(app, cx)
        drawOutlinedPixelText('YOU WIN!', cx, 212, 6, WIN_GREEN, WIN_SHADOW)
        drawLabel('LAST ONE STANDING', cx, 290, size=18, bold=True,
                  fill=TEXT_BROWN, font='monospace')
    else:
        drawFallenIcon(app, cx)
        drawOutlinedPixelText('YOU FELL!', cx, 212, 6, FELL_RED,
                              FELL_SHADOW)
        drawLabel('INTO THE VOID', cx, 290, size=18, bold=True,
                  fill=TEXT_BROWN, font='monospace')

    drawStatRow(SURVIVED_ROW, 'SURVIVED', f'{app.timeSurvived // 30}s',
                False)
    drawStatRow(BEST_ROW, 'BEST', f'{app.bestTime // 30}s', app.newBest)

    drawButton(app, PLAY_AGAIN_BUTTON, 'PLAY AGAIN', 'PRESS SPACE', True,
               26)
    drawButton(app, CHANGE_SETUP_BUTTON, 'CHANGE SETUP', 'PRESS M', False,
               22)


def drawWinnerTile(app, cx):
    # A big sand tile with your character jumping on it
    tileLeft = cx - 60
    tileTop = 62
    drawRect(tileLeft, tileTop, 120, 112, fill=SAND, border=SPECK_LIGHT,
             borderWidth=3)
    drawRect(tileLeft, tileTop + 112, 120, 10, fill=SIDE_TOP)
    drawRect(tileLeft, tileTop + 122, 120, 10, fill=SIDE_BOTTOM)

    # Jump: abs(sin) goes 0 -> 1 -> 0 over and over, like bouncing
    height = abs(math.sin(app.frame / 7))
    feetY = tileTop + 100
    pixel = 3
    # The shadow stays on the ground and shrinks while you're in the air
    shadowWidth = 40 - 16 * height
    drawOval(cx, feetY + 2, shadowWidth, 8, fill='black', opacity=25)
    drawSprite(app.player, cx, feetY - 22 * height, pixel, 100)
    drawWinnerExtras(app.player, cx, feetY - 22 * height, pixel)

    # Confetti squares bobbing around the tile
    bits = [(-80, -10), (-50, -28), (-12, -36), (24, -30), (58, -22),
            (82, 6), (-86, 34), (78, 48)]
    for i in range(len(bits)):
        (dx, dy) = bits[i]
        bob = 4 * math.sin(app.frame / 8 + i)
        color = CONFETTI_COLORS[i % len(CONFETTI_COLORS)]
        drawRect(cx + dx, tileTop + 20 + dy + bob, 8, 8, fill=color)


def drawWinnerExtras(runner, x, y, pixel):
    # Crown and raised arms, using the same grid as drawSprite
    left = x - 7 * pixel
    top = y - 17 * pixel
    colors = {'outline': OUTLINE, 'skin': SKIN, 'gold': 'gold',
              'shirt': runner.shirt}
    for (col, row, w, h, colorName) in WINNER_EXTRAS:
        drawRect(left + col * pixel, top + row * pixel, w * pixel, h * pixel,
                 fill=colors[colorName])


def drawStatRow(box, name, value, isNew):
    (left, top, width, height) = box
    drawRect(left, top, width, height, fill=ROW_COLOR, border=OUTLINE,
             borderWidth=3)
    centerY = top + height / 2
    drawLabel(name, left + 22, centerY, size=18, bold=True,
              fill=TEXT_BROWN, align='left', font='monospace')
    drawLabel(value, left + width - 22, centerY, size=26, bold=True,
              fill=OUTLINE, align='right', font='monospace')
    if isNew:
        # Orange "NEW!" badge next to the word BEST
        drawRect(left + 82, centerY - 14, 74, 28, fill=SELECTED,
                 border=OUTLINE, borderWidth=2)
        drawLabel('NEW!', left + 119, centerY, size=15, bold=True,
                  fill=OUTLINE, font='monospace')


def drawGameOver(app):
    drawResultPopup(app)


def drawFallenIcon(app, cx):
    # Your character standing on a dark block of the void, with gold
    # sparkles twinkling around it
    slabTop = 156
    drawRect(cx - 62, slabTop, 124, 30, fill=HOLE, border=OUTLINE,
             borderWidth=3)
    drawRect(cx - 40, slabTop + 14, 8, 3, fill=VOID)     # little details
    drawRect(cx + 26, slabTop + 9, 10, 3, fill=VOID)
    drawSprite(app.player, cx, slabTop + 10, 3, 100)

    sparkles = [(cx - 54, 92), (cx + 50, 80), (cx + 62, 122)]
    for i in range(len(sparkles)):
        (x, y) = sparkles[i]
        # Each sparkle grows and shrinks at its own time
        size = 5 + 2 * math.sin(app.frame / 6 + i * 2)
        drawRect(x - size, y - 1, size * 2, 3, fill='gold')
        drawRect(x - 1, y - size, 3, size * 2, fill='gold')


runApp(width=WIDTH, height=HEIGHT)