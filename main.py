import math
import random
import sys

import pygame

# Poach Everything — a small, asset-free, ray-cast forest hunting game.
# Requires Python 3 and pygame (pip install pygame).
pygame.init()
pygame.display.set_caption("Poach Everything")
W, H = 960, 600
screen = pygame.display.set_mode((W, H), pygame.RESIZABLE)
clock = pygame.time.Clock()
FONT = pygame.font.SysFont("segoeui", 18)
SMALL = pygame.font.SysFont("segoeui", 14)
BIG = pygame.font.SysFont("segoeui", 42, bold=True)

MAP_W = MAP_H = 32
world = [[0 for _ in range(MAP_W)] for _ in range(MAP_H)]
# Perimeter walls.
for x in range(MAP_W):
    world[0][x] = world[MAP_H - 1][x] = 1
for y in range(MAP_H):
    world[y][0] = world[y][MAP_W - 1] = 1
# Procedural tree trunks; leave a clearing around the camp and player start.
random.seed(17)
for _ in range(110):
    x, y = random.randrange(2, MAP_W - 2), random.randrange(2, MAP_H - 2)
    if (x - 16) ** 2 + (y - 16) ** 2 > 18 and (x - 16) ** 2 + (y - 23) ** 2 > 9:
        world[y][x] = 1

RARITIES = [
    ("Common", .25, 2, (225, 225, 220)),
    ("Uncommon", .10, 5, (119, 220, 145)),
    ("Rare", .04, 12, (104, 186, 255)),
    ("Mythic", .02, 35, (220, 119, 255)),
    ("Legendary", .002, 150, (255, 211, 94)),
    ("Impossible", .0001, 2500, (255, 93, 112)),
]
GUNS = [("Old Rifle", 0), ("Trailblazer", 45), ("Longshot", 160), ("Warden", 550)]
player = [16.5, 23.0]
yaw = -math.pi / 2
ammo, magazine, gun_level, damage = 8, 8, 0, 1
cash, pelts, pelt_value = 20, 0, 0
animals = []
message, message_until = "", 0
shop_open = False
shot_flash = 0


def new_animal():
    r = random.random()
    cumulative = 0
    tier = None
    for candidate in RARITIES:
        cumulative += candidate[1]
        if r < cumulative:
            tier = candidate
            break
    if tier is None:
        return
    for _ in range(100):
        a = random.random() * math.tau
        d = random.uniform(5, 18)
        x, y = player[0] + math.cos(a) * d, player[1] + math.sin(a) * d
        ix, iy = int(x), int(y)
        if 1 <= ix < MAP_W - 1 and 1 <= iy < MAP_H - 1 and not world[iy][ix]:
            animals.append({"x": x, "y": y, "tier": tier, "hp": 1 if damage >= 4 else (2 if damage >= 2 else 3), "phase": random.random() * 8})
            return


for _ in range(35):
    new_animal()


def say(text):
    global message, message_until
    message, message_until = text, pygame.time.get_ticks() + 2200


def blocked(x, y):
    return world[int(y)][int(x)] != 0


def move(dx, dy):
    # Small axis-separated collision gives smooth movement around trunks.
    r = .22
    if not blocked(player[0] + dx + math.copysign(r, dx or 1), player[1]):
        player[0] += dx
    if not blocked(player[0], player[1] + dy + math.copysign(r, dy or 1)):
        player[1] += dy


def shoot():
    global ammo, pelts, pelt_value, shot_flash
    if ammo <= 0:
        say("Out of ammo — press R to reload.")
        return
    ammo -= 1
    shot_flash = 5
    best = None
    best_score = .075
    for animal in animals:
        dx, dy = animal["x"] - player[0], animal["y"] - player[1]
        dist = math.hypot(dx, dy)
        if dist > 17:
            continue
        diff = (math.atan2(dy, dx) - yaw + math.pi) % math.tau - math.pi
        score = abs(diff) + max(0, dist - 10) * .001
        if score < best_score:
            best, best_score = animal, score
    if best:
        best["hp"] -= 1
        if best["hp"] <= 0:
            animals.remove(best)
            pelts += 1
            pelt_value += best["tier"][2]
            say(f"{best['tier'][0]} pelt collected — £{best['tier'][2]}!")
        else:
            say("Hit! Aim and fire again.")
    else:
        say("Missed — line up an animal with the crosshair.")


def render_world():
    sw, sh = screen.get_size()
    horizon = sh // 2
    sky = (132, 169, 150)
    ground = (80, 104, 65)
    screen.fill(sky)
    pygame.draw.rect(screen, ground, (0, horizon, sw, sh - horizon))
    # Ray-cast each vertical strip against the forest grid.
    strip = max(2, sw // 480)
    zbuffer = [99.0] * (sw // strip + 1)
    for sx in range(0, sw, strip):
        ray_angle = yaw - math.radians(33) + (sx / sw) * math.radians(66)
        rx, ry = math.cos(ray_angle), math.sin(ray_angle)
        mx, my = int(player[0]), int(player[1])
        ddx = abs(1 / rx) if rx else 1e30
        ddy = abs(1 / ry) if ry else 1e30
        stepx = 1 if rx >= 0 else -1
        stepy = 1 if ry >= 0 else -1
        sdx = (mx + 1 - player[0]) * ddx if rx >= 0 else (player[0] - mx) * ddx
        sdy = (my + 1 - player[1]) * ddy if ry >= 0 else (player[1] - my) * ddy
        side, hit = 0, False
        for _ in range(50):
            if sdx < sdy:
                sdx += ddx; mx += stepx; side = 0
            else:
                sdy += ddy; my += stepy; side = 1
            if world[my][mx]:
                hit = True
                break
        dist = max(.15, (sdy - ddy if side else sdx - ddx) * math.cos(ray_angle - yaw)) if hit else 30
        idx = min(len(zbuffer) - 1, sx // strip)
        zbuffer[idx] = dist
        wall_h = min(sh * 2, int(sh * .82 / dist))
        top = horizon - wall_h // 2
        # Bark color with distance fog and alternating sides.
        fog = min(.82, dist / 29)
        base = (91, 70, 46) if side == 0 else (67, 57, 39)
        col = tuple(int(c * (1 - fog) + (96 if i == 1 else 104) * fog) for i, c in enumerate(base))
        pygame.draw.rect(screen, col, (sx, top, strip + 1, wall_h))
        # Leafy crown above the trunk, as a simple polygonal canopy.
        crown_h = wall_h * .74
        crown_w = wall_h * .55
        cx = sx + strip // 2
        pygame.draw.polygon(screen, (43, 82, 49), [(cx, top - crown_h * .55), (cx + crown_w / 2, top + crown_h * .3), (cx - crown_w / 2, top + crown_h * .3)])
        pygame.draw.polygon(screen, (57, 101, 57), [(cx, top - crown_h * .4), (cx + crown_w * .38, top + crown_h * .18), (cx - crown_w * .38, top + crown_h * .18)])
    # Draw animals far-to-near as billboard sprites.
    def animal_dist(a): return math.hypot(a["x"] - player[0], a["y"] - player[1])
    for a in sorted(animals, key=animal_dist, reverse=True):
        dx, dy = a["x"] - player[0], a["y"] - player[1]
        dist = animal_dist(a)
        rel = (math.atan2(dy, dx) - yaw + math.pi) % math.tau - math.pi
        if abs(rel) > math.radians(38) or dist < .3:
            continue
        sx = int(sw / 2 + math.tan(rel) * sw * .78)
        size = min(sh * 1.15, int(sh * .48 / dist))
        if size < 4 or sx < 0 or sx >= sw:
            continue
        zi = min(len(zbuffer) - 1, max(0, sx // strip))
        if dist > zbuffer[zi] + .3:
            continue
        sy = horizon + size // 3
        col = a["tier"][3]
        # Four-legged stylized deer/forest animal.
        pygame.draw.ellipse(screen, (35, 38, 29), (sx - size * .34, sy - size * .34, size * .65, size * .42))
        pygame.draw.ellipse(screen, col, (sx - size * .34, sy - size * .7, size * .68, size * .42))
        pygame.draw.ellipse(screen, col, (sx + size * .13, sy - size * .82, size * .3, size * .28))
        leg = max(2, size // 15)
        for lx in (sx - size * .22, sx + size * .16):
            pygame.draw.line(screen, (45, 39, 29), (lx, sy - size * .4), (lx - size * .02, sy - size * .08), leg)
        if size > 22:
            label = SMALL.render(a["tier"][0], True, col)
            screen.blit(label, (sx - label.get_width() // 2, sy - size - 18))
    # Camp marker, visible when looking roughly toward the starting clearing.
    dx, dy = 16.5 - player[0], 16.5 - player[1]
    dist = math.hypot(dx, dy)
    rel = (math.atan2(dy, dx) - yaw + math.pi) % math.tau - math.pi
    if abs(rel) < math.radians(30) and dist > 1:
        cx = int(sw / 2 + math.tan(rel) * sw * .78)
        size = max(8, min(70, int(sh * .55 / dist)))
        if 0 < cx < sw:
            pygame.draw.polygon(screen, (151, 105, 66), [(cx, horizon), (cx - size, horizon + size // 2), (cx + size, horizon + size // 2)])
            pygame.draw.rect(screen, (61, 43, 31), (cx - size // 5, horizon + size // 4, size * 2 // 5, size // 4))
    # Crosshair and weapon silhouette.
    pygame.draw.line(screen, (245, 242, 226), (sw // 2 - 8, horizon), (sw // 2 + 8, horizon), 2)
    pygame.draw.line(screen, (245, 242, 226), (sw // 2, horizon - 8), (sw // 2, horizon + 8), 2)
    pygame.draw.polygon(screen, (28, 31, 26), [(sw * .58, sh), (sw * .60, sh * .84), (sw * .65, sh * .84), (sw * .69, sh)])
    pygame.draw.rect(screen, (91, 66, 42), (sw * .60, sh * .91, sw * .07, sh * .09))
    if shot_flash:
        pygame.draw.circle(screen, (255, 223, 125), (sw // 2, horizon), 9 + shot_flash * 2)


def text(s, x, y, color=(245, 242, 226), font=FONT):
    screen.blit(font.render(s, True, color), (x, y))


def draw_ui():
    sw, sh = screen.get_size()
    pygame.draw.rect(screen, (12, 24, 17), (12, 12, 245, 112), border_radius=9)
    pygame.draw.rect(screen, (214, 230, 207), (12, 12, 245, 112), 1, border_radius=9)
    text(f"£{cash} cash", 24, 20, (232, 201, 111))
    text(f"Furs: {pelts} (£{pelt_value})", 24, 45)
    text(f"{GUNS[gun_level][0]}   Ammo {ammo}/{magazine}", 24, 70)
    text("WASD move · Mouse/←→ look · Click shoot · R reload · E camp", 14, sh - 27, (245, 242, 226), SMALL)
    if pygame.time.get_ticks() < message_until:
        label = FONT.render(message, True, (255, 232, 166))
        screen.blit(label, (sw // 2 - label.get_width() // 2, 20))
    if shop_open:
        rect = pygame.Rect(sw // 2 - 240, sh // 2 - 160, 480, 320)
        pygame.draw.rect(screen, (14, 29, 21), rect, border_radius=14)
        pygame.draw.rect(screen, (220, 230, 210), rect, 2, border_radius=14)
        text("Camp & Outfitters", rect.x + 24, rect.y + 20, (232, 201, 111), BIG)
        text("Press E to close · sell furs and upgrade", rect.x + 25, rect.y + 77, (210, 220, 204), SMALL)
        text(f"S  Sell all {pelts} furs for £{pelt_value}", rect.x + 28, rect.y + 125)
        next_gun = gun_level + 1
        if next_gun < len(GUNS):
            text(f"U  Buy {GUNS[next_gun][0]} — £{GUNS[next_gun][1]} (damage + magazine)", rect.x + 28, rect.y + 165)
        else:
            text("U  Best rifle already owned", rect.x + 28, rect.y + 165)
        text("A  Refill magazine — £4", rect.x + 28, rect.y + 205)
        text("Common 1/4  ·  Uncommon 1/10  ·  Rare 1/25", rect.x + 28, rect.y + 250, (190, 210, 185), SMALL)
        text("Mythic 1/50  ·  Legendary 1/500  ·  Impossible 1/10,000", rect.x + 28, rect.y + 274, (190, 210, 185), SMALL)


def near_camp():
    return math.hypot(player[0] - 16.5, player[1] - 16.5) < 3.2


def main():
    global yaw, ammo, cash, pelts, pelt_value, gun_level, damage, magazine, shop_open, shot_flash
    running = True
    pygame.event.set_grab(False)
    while running:
        dt = min(clock.tick(60) / 1000, .05)
        sw, sh = screen.get_size()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_e:
                    if shop_open:
                        shop_open = False
                    elif near_camp():
                        shop_open = True
                    else:
                        say("Return to the camp clearing to trade.")
                elif shop_open and event.key == pygame.K_s:
                    if pelts:
                        cash += pelt_value
                        say(f"Sold {pelts} furs for £{pelt_value}!")
                        pelts = pelt_value = 0
                    else:
                        say("No furs to sell.")
                elif shop_open and event.key == pygame.K_u:
                    nxt = gun_level + 1
                    if nxt < len(GUNS) and cash >= GUNS[nxt][1]:
                        cash -= GUNS[nxt][1]
                        gun_level = nxt
                        damage += 1
                        magazine += 4
                        ammo = magazine
                        say(f"Purchased {GUNS[nxt][0]}!")
                    else:
                        say("Not enough cash for that upgrade.")
                elif shop_open and event.key == pygame.K_a:
                    if cash >= 4 and ammo < magazine:
                        cash -= 4
                        ammo = magazine
                        say("Magazine refilled.")
                    else:
                        say("No refill needed, or not enough cash.")
                elif event.key == pygame.K_r and not shop_open:
                    ammo = magazine
                    say("Reloaded.")
                elif event.key == pygame.K_SPACE and not shop_open:
                    shoot()
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and not shop_open:
                shoot()
            elif event.type == pygame.MOUSEMOTION and pygame.mouse.get_focused() and not shop_open:
                yaw += event.rel[0] * .003
        keys = pygame.key.get_pressed()
        if not shop_open:
            forward = (keys[pygame.K_w] or keys[pygame.K_UP]) - (keys[pygame.K_s] or keys[pygame.K_DOWN])
            side = keys[pygame.K_d] - keys[pygame.K_a]
            yaw += (keys[pygame.K_RIGHT] - keys[pygame.K_LEFT]) * dt * 1.8
            if forward or side:
                norm = math.hypot(forward, side)
                speed = 3.6 * dt / norm
                move((math.cos(yaw) * forward - math.sin(yaw) * side) * speed,
                     (math.sin(yaw) * forward + math.cos(yaw) * side) * speed)
        for a in animals:
            a["phase"] += dt
        if len(animals) < 22 and random.random() < dt * .12:
            new_animal()
        render_world()
        draw_ui()
        pygame.display.flip()
        shot_flash = max(0, shot_flash - 1)
    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()
