import os
import sys
import pygame
import random
import math
import time

# =============================
# Fix cho pygbag (web build)
# =============================
IS_WEB = sys.platform == "emscripten"

if IS_WEB:
    # Vô hiệu hóa mixer trên web để tránh crash
    pygame.mixer.init = lambda *a, **k: None

# Initialize Pygame
pygame.init()

# Screen setup
WIDTH = 800
HEIGHT = 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("O Shooter - Weapon Only Update")

# Colors
WHITE = (255, 255, 255)
RED = (255, 0, 0)
GREEN = (0, 255, 0)
BLUE = (0, 0, 255)
YELLOW = (255, 255, 0)
ORANGE = (255, 165, 0)
GRAY = (150, 150, 150)

# Background
try:
    background = pygame.image.load("space.png").convert()
    background = pygame.transform.scale(background, (WIDTH, HEIGHT))
except pygame.error:
    # Tạo background đơn giản nếu không load được file
    background = pygame.Surface((WIDTH, HEIGHT))
    background.fill((0, 0, 50))  # Màu xanh đậm
bg_y = 0

# ================= PLAYER =================
class Player:
    def __init__(self):
        self.width = 80
        self.height = 90
        self.x = WIDTH // 2 - self.width // 2
        self.y = HEIGHT - 60
        self.speed = 8
        self.health = 200      # Tăng máu lên 200
        self.max_health = 200  # Tăng máu tối đa lên 200
        self.shield = 0
        self.weapon_type = 1
        self.multi_bullet = 1  # Số đạn bắn cùng lúc
        self.set_weapon(self.weapon_type)

    def set_weapon(self, weapon_type):
        """Đổi súng mới - đảm bảo tất cả Dobby có kích thước bằng nhau"""
        self.weapon_type = weapon_type
        try:
            # Load hình ảnh gốc
            original_image = pygame.image.load(f"dobby_shooter{weapon_type}.png").convert_alpha()
            # Scale về kích thước cố định để đảm bảo tất cả Dobby đều bằng nhau
            self.image = pygame.transform.scale(original_image, (self.width, self.height))
        except pygame.error:
            # Tạo hình ảnh mặc định nếu không load được file - cùng kích thước
            self.image = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
            pygame.draw.rect(self.image, BLUE, (0, 0, self.width, self.height))
            pygame.draw.rect(self.image, WHITE, (10, 10, self.width-20, self.height-20))

    def draw(self):
        keys = pygame.key.get_pressed()
        rotated = self.image
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            rotated = pygame.transform.rotate(self.image, 15)
        elif keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            rotated = pygame.transform.rotate(self.image, -15)
        elif keys[pygame.K_UP] or keys[pygame.K_w]:
            rotated = pygame.transform.rotate(self.image, 0)  # Hướng lên
        elif keys[pygame.K_DOWN] or keys[pygame.K_s]:
            rotated = pygame.transform.rotate(self.image, 0)  # Hướng xuống
        
        # Đảm bảo vị trí vẽ luôn căn giữa để kích thước Dobby không thay đổi
        draw_x = self.x + (self.width - rotated.get_width()) // 2
        draw_y = self.y + (self.height - rotated.get_height()) // 2
        screen.blit(rotated, (draw_x, draw_y))

        # Health bar
        pygame.draw.rect(screen, RED, (self.x, self.y - 30, self.width, 5))
        pygame.draw.rect(screen, GREEN, (self.x, self.y - 30,
                                         self.width * (self.health / self.max_health), 5))

    def move(self, keys):
        # Di chuyển trái/phải
        if (keys[pygame.K_LEFT] or keys[pygame.K_a]) and self.x > 0: 
            self.x -= self.speed
        if (keys[pygame.K_RIGHT] or keys[pygame.K_d]) and self.x < WIDTH - self.width: 
            self.x += self.speed
        # Di chuyển lên/xuống
        if (keys[pygame.K_UP] or keys[pygame.K_w]) and self.y > 0: 
            self.y -= self.speed
        if (keys[pygame.K_DOWN] or keys[pygame.K_s]) and self.y < HEIGHT - self.height: 
            self.y += self.speed

    def shoot(self):
        """Bắn đạn theo súng hiện tại với multi-bullet"""
        bullets = []
        center_x = self.x + self.width // 2
        center_y = self.y + 20
        
        if self.multi_bullet == 1:
            # Bắn 1 đạn
            bullets.append(Bullet(center_x, center_y, self.weapon_type))
        elif self.multi_bullet == 2:
            # Bắn 2 đạn
            bullets.append(Bullet(center_x - 15, center_y, self.weapon_type))
            bullets.append(Bullet(center_x + 15, center_y, self.weapon_type))
        elif self.multi_bullet == 3:
            # Bắn 3 đạn
            bullets.append(Bullet(center_x - 20, center_y, self.weapon_type))
            bullets.append(Bullet(center_x, center_y, self.weapon_type))
            bullets.append(Bullet(center_x + 20, center_y, self.weapon_type))
        
        return bullets


# ================= BULLETS =================
class Bullet:
    def __init__(self, x, y, weapon_type, speed_y=-12, speed_x=0):
        self.x = x
        self.y = y
        self.speed_y = speed_y
        self.speed_x = speed_x
        self.glow_timer = 0  # Timer cho hiệu ứng ánh sáng
        # Sát thương theo loại vũ khí
        if weapon_type == 1:
            self.damage = 1
        elif weapon_type == 2:
            self.damage = 2
        elif weapon_type == 3:
            self.damage = 3
        else:
            self.damage = 1
        try:
            self.image = pygame.image.load(f"bullet{weapon_type}.png").convert_alpha()
            self.image = pygame.transform.scale(self.image, (25, 50))
        except pygame.error:
            self.image = pygame.Surface((25, 50), pygame.SRCALPHA)
            pygame.draw.rect(self.image, YELLOW, (0, 0, 25, 50))
            pygame.draw.rect(self.image, ORANGE, (5, 5, 15, 40))

    def draw(self):
        self.glow_timer += 1
        
        # Tạo hiệu ứng ánh sáng đẹp hơn cho đạn
        time_factor = self.glow_timer * 0.2
        
        # Màu sắc gradient động - đảm bảo giá trị trong khoảng 0-255
        r = max(0, min(255, int(255 * (0.5 + 0.5 * math.sin(time_factor)))))
        g = max(0, min(255, int(255 * (0.3 + 0.7 * math.sin(time_factor + 2)))))
        b = max(0, min(255, int(255 * (0.1 + 0.9 * math.sin(time_factor + 4)))))
        
        # Vẽ nhiều vòng sáng với màu sắc khác nhau
        for i in range(4):
            radius = 15 + i * 3 + int(3 * math.sin(time_factor + i))
            alpha = 60 - i * 12
            if alpha > 0:
                glow_surface = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
                # Sử dụng màu RGB thay vì RGBA
                color = (r, g, b)
                pygame.draw.circle(glow_surface, color, (radius, radius), radius)
                # Đặt alpha cho toàn bộ surface
                glow_surface.set_alpha(alpha)
                screen.blit(glow_surface, (int(self.x - radius), int(self.y - radius)))
        
        # Vẽ đạn chính với hiệu ứng xoay nhẹ
        angle = math.sin(time_factor * 0.5) * 5
        rotated_bullet = pygame.transform.rotate(self.image, angle)
        screen.blit(rotated_bullet, (int(self.x - rotated_bullet.get_width() / 2),
                                     int(self.y - rotated_bullet.get_height() / 2)))

    def move(self):
        self.y += self.speed_y
        self.x += self.speed_x


# ================= ENEMY =================
class Hippo:
    def __init__(self, level):
        self.width = 60
        self.height = 60
        self.x = random.randint(0, WIDTH - self.width)
        self.y = random.randint(-150, -self.height)
        self.speed = 2 + level * 0.7  # tăng tốc độ theo level
        self.health = 1 + level // 2 + level  # tăng máu theo level
        self.shoot_timer = random.randint(60, max(30, 120 - level * 5))  # bắn nhanh hơn
        self.image = pygame.image.load("hippo.png").convert_alpha()
        self.image = pygame.transform.scale(self.image, (self.width, self.height))
        self.angle = random.uniform(0, math.pi * 2)

    def draw(self):
        screen.blit(self.image, (self.x, self.y))

    def move(self, slow_factor=1.0):
        self.y += self.speed * slow_factor
        self.x += math.sin(pygame.time.get_ticks() * 0.005 + self.angle) * 2
        self.shoot_timer -= 1
        if self.shoot_timer <= 0:
            self.shoot_timer = random.randint(60, 120)
            return EnemyBullet(self.x + self.width // 2, self.y + self.height)
        return None


# ================= ENEMY BULLET =================
class EnemyBullet:
    def __init__(self, x, y, speed=6, speed_x=0):
        self.x = x
        self.y = y
        self.radius = 6
        self.speed = speed
        self.speed_x = speed_x

    def draw(self):
        pygame.draw.circle(screen, ORANGE, (int(self.x), int(self.y)), self.radius)

    def move(self, slow_factor=1.0):
        self.y += self.speed * slow_factor
        self.x += self.speed_x * slow_factor


# ================= BOSS =================
class Boss:
    def __init__(self, level):
        self.width = 120
        self.height = 120
        self.x = WIDTH // 2 - self.width // 2
        self.y = 50
        self.speed = 2 + level * 0.2  # tăng tốc độ nhẹ
        self.health = 50 + level * 40  # tăng máu mạnh hơn
        self.max_health = self.health
        self.shoot_timer = 0
        self.move_timer = 0
        self.direction = 1
        try:
            self.image = pygame.image.load("hippo.png").convert_alpha()
            self.image = pygame.transform.scale(self.image, (self.width, self.height))
        except pygame.error:
            # Tạo hình ảnh boss mặc định
            self.image = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
            pygame.draw.rect(self.image, RED, (0, 0, self.width, self.height))
            pygame.draw.rect(self.image, YELLOW, (10, 10, self.width-20, self.height-20))

    def draw(self):
        # Vẽ boss với hiệu ứng nhấp nháy
        if self.shoot_timer % 10 < 5:
            screen.blit(self.image, (self.x, self.y))
        
        # Health bar cho boss
        bar_width = 200
        bar_height = 20
        bar_x = WIDTH // 2 - bar_width // 2
        bar_y = 10
        
        pygame.draw.rect(screen, RED, (bar_x, bar_y, bar_width, bar_height))
        pygame.draw.rect(screen, GREEN, (bar_x, bar_y, 
                                       bar_width * (self.health / self.max_health), bar_height))

    def move(self):
        self.move_timer += 1
        self.shoot_timer += 1
        
        # Di chuyển boss qua lại
        if self.move_timer % 60 == 0:
            self.direction *= -1
        
        self.x += self.speed * self.direction
        
        # Giới hạn di chuyển
        if self.x <= 0:
            self.x = 0
            self.direction = 1
        elif self.x >= WIDTH - self.width:
            self.x = WIDTH - self.width
            self.direction = -1

    def shoot(self):
        bullets = []
        if self.shoot_timer % 60 == 0:
            center_x = self.x + self.width // 2
            y = self.y + self.height
            # 3 viên: trái, giữa, phải (góc lệch)
            bullets.append(EnemyBullet(center_x, y, 4, 0))      # Giữa
            bullets.append(EnemyBullet(center_x, y, 4, -3))     # Trái
            bullets.append(EnemyBullet(center_x, y, 4, 3))      # Phải
        return bullets


# ================= POWER-UP (Weapon only) =================
class PowerUp:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.weapon_type = random.choice([1, 2, 3])
        self.glow_timer = 0  # Timer cho hiệu ứng nhấp nháy
        try:
            self.image = pygame.image.load(f"weapon{self.weapon_type}.png").convert_alpha()
            self.image = pygame.transform.scale(self.image, (80, 80))  # Tăng kích thước lên 80x80
        except pygame.error:
            # Tạo hình ảnh weapon mặc định nếu không load được file
            self.image = pygame.Surface((80, 80), pygame.SRCALPHA)
            pygame.draw.rect(self.image, GREEN, (0, 0, 80, 80))
            pygame.draw.rect(self.image, WHITE, (10, 10, 60, 60))
            pygame.draw.rect(self.image, RED, (25, 25, 30, 30))

    def draw(self):
        self.glow_timer += 1
        
        # Tạo hiệu ứng màu sắc đẹp hơn
        time_factor = self.glow_timer * 0.15
        
        # Màu sắc rainbow động - đảm bảo giá trị trong khoảng 0-255
        r = max(0, min(255, int(255 * (0.5 + 0.5 * math.sin(time_factor)))))
        g = max(0, min(255, int(255 * (0.5 + 0.5 * math.sin(time_factor + 2.09)))))
        b = max(0, min(255, int(255 * (0.5 + 0.5 * math.sin(time_factor + 4.18)))))
        
        # Vẽ nhiều vòng sáng với hiệu ứng xoáy
        for i in range(5):
            radius = 45 + i * 8 + int(8 * math.sin(time_factor + i * 0.5))
            alpha = 80 - i * 15
            if alpha > 0 and radius > 0:
                glow_surface = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
                # Sử dụng màu RGB thay vì RGBA
                color = (r, g, b)
                pygame.draw.circle(glow_surface, color, (radius, radius), radius)
                # Đặt alpha cho toàn bộ surface
                glow_surface.set_alpha(alpha)
                screen.blit(glow_surface, (self.x + 40 - radius, self.y + 40 - radius))
        
        # Vẽ item chính với hiệu ứng xoay và scale
        scale_factor = 1.0 + 0.1 * math.sin(time_factor * 2)
        angle = math.sin(time_factor) * 10
        
        # Tạo item với hiệu ứng
        scaled_image = pygame.transform.scale(self.image, 
                                            (int(80 * scale_factor), int(80 * scale_factor)))
        rotated_image = pygame.transform.rotate(scaled_image, angle)
        
        # Vẽ item
        screen.blit(rotated_image, (self.x + 40 - rotated_image.get_width() // 2,
                                   self.y + 40 - rotated_image.get_height() // 2))
        
        # Thêm viền sáng động
        border_alpha = int(100 + 50 * math.sin(time_factor * 3))
        border_color = (r, g, b)
        border_surface = pygame.Surface((84, 84), pygame.SRCALPHA)
        pygame.draw.rect(border_surface, border_color, (0, 0, 84, 84), 4)
        border_surface.set_alpha(border_alpha)
        screen.blit(border_surface, (self.x - 2, self.y - 2))

    def move(self):
        self.y += 3


# ================= MULTI-BULLET POWER-UP =================
class MultiBulletPowerUp:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.multi_type = random.choice([2, 3])
        self.glow_timer = 0
        self.image = pygame.Surface((48, 48), pygame.SRCALPHA)
        # Vẽ hình tròn nền
        color = (0, 180, 255) if self.multi_type == 2 else (180, 0, 180)
        pygame.draw.circle(self.image, color, (24, 24), 24)
        pygame.draw.circle(self.image, WHITE, (24, 24), 20)
        # Vẽ viên đạn
        if self.multi_type == 2:
            pygame.draw.rect(self.image, YELLOW, (10, 12, 8, 24), border_radius=4)
            pygame.draw.rect(self.image, YELLOW, (30, 12, 8, 24), border_radius=4)
        else:
            pygame.draw.rect(self.image, YELLOW, (7, 12, 7, 24), border_radius=4)
            pygame.draw.rect(self.image, YELLOW, (20, 12, 7, 24), border_radius=4)
            pygame.draw.rect(self.image, YELLOW, (33, 12, 7, 24), border_radius=4)

    def draw(self):
        self.glow_timer += 1
        time_factor = self.glow_timer * 0.15
        # Hiệu ứng sáng động
        for i in range(2):
            radius = 28 + int(2 * math.sin(time_factor + i))
            alpha = 60 - i * 20
            if alpha > 0:
                glow_surface = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
                color = (0, 180, 255) if self.multi_type == 2 else (180, 0, 180)
                pygame.draw.circle(glow_surface, color, (radius, radius), radius)
                glow_surface.set_alpha(alpha)
                screen.blit(glow_surface, (self.x + 24 - radius, self.y + 24 - radius))
        # Vẽ item chính
        screen.blit(self.image, (self.x, self.y))

    def move(self):
        self.y += 3


# ================= HEALTH-UP ITEM =================
class HealthUp:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.glow_timer = 0
        self.image = pygame.Surface((48, 48), pygame.SRCALPHA)
        pygame.draw.circle(self.image, (0, 220, 0), (24, 24), 24)
        pygame.draw.rect(self.image, WHITE, (18, 10, 12, 28))
        pygame.draw.rect(self.image, WHITE, (10, 18, 28, 12))

    def draw(self):
        self.glow_timer += 1
        # Hiệu ứng sáng động
        time_factor = self.glow_timer * 0.15
        for i in range(2):
            radius = 28 + int(2 * math.sin(time_factor + i))
            alpha = 60 - i * 20
            if alpha > 0:
                glow_surface = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
                pygame.draw.circle(glow_surface, (0, 255, 0), (radius, radius), radius)
                glow_surface.set_alpha(alpha)
                screen.blit(glow_surface, (self.x + 24 - radius, self.y + 24 - radius))
        screen.blit(self.image, (self.x, self.y))

    def move(self):
        self.y += 3


# ================= SHIELD-UP ITEM =================
class ShieldUp:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.glow_timer = 0
        self.image = pygame.Surface((48, 48), pygame.SRCALPHA)
        pygame.draw.circle(self.image, (0, 180, 255), (24, 24), 24)
        pygame.draw.circle(self.image, WHITE, (24, 24), 18, 3)
        pygame.draw.rect(self.image, (0, 180, 255), (16, 24, 16, 10))

    def draw(self):
        self.glow_timer += 1
        time_factor = self.glow_timer * 0.15
        for i in range(2):
            radius = 28 + int(2 * math.sin(time_factor + i))
            alpha = 60 - i * 20
            if alpha > 0:
                glow_surface = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
                pygame.draw.circle(glow_surface, (0, 180, 255), (radius, radius), radius)
                glow_surface.set_alpha(alpha)
                screen.blit(glow_surface, (self.x + 24 - radius, self.y + 24 - radius))
        screen.blit(self.image, (self.x, self.y))

    def move(self):
        self.y += 3


# ================= EXPLOSION =================
class Explosion:
    def __init__(self, x, y, size=30, life=20):
        self.x = x
        self.y = y
        self.radius = 5
        self.max_radius = size
        self.life = life

    def draw(self):
        if self.life > 0:
            pygame.draw.circle(screen, RED, (self.x, self.y), self.radius)
            pygame.draw.circle(screen, YELLOW, (self.x, self.y), max(0, self.radius - 5))
            self.radius += 2
            self.life -= 1


# ================= INIT GAME =================
def init_game(level=1):
    player = Player()
    bullets = []
    enemy_bullets = []
    # Tăng quái ở level 1, tăng nhẹ ở các level tiếp theo
    hippo_count = 4 if level == 1 else 2 + (level // 3)
    hippos = [Hippo(level) for _ in range(hippo_count)]
    powerups = []
    multi_bullet_powerups = []
    explosions = []
    healthups = []         # <--- Thêm dòng này
    shieldups = []         # <--- Thêm dòng này
    score = 0
    slow_motion = 0
    boss = None
    boss_timer = 0
    boss_spawned = False
    return player, bullets, enemy_bullets, hippos, powerups, multi_bullet_powerups, explosions, healthups, shieldups, score, level, slow_motion, boss, boss_timer, boss_spawned


# ================= MAIN LOOP =================
clock = pygame.time.Clock()
level = 1  # Khởi tạo level trước
player, bullets, enemy_bullets, hippos, powerups, multi_bullet_powerups, explosions, healthups, shieldups, score, level, slow_motion, boss, boss_timer, boss_spawned = init_game(level)
running = True
last_level_up = time.time()
level_start_time = time.time()
game_state = "waiting"  # "playing", "stage_clear", "waiting"
stage_clear_time = 0

# Thêm biến trạng thái boss rơi
boss_dead_fall = False
boss_fall_speed = 8
boss_fall_y = 0

# Thêm biến này ở đầu MAIN LOOP (trước while running):
hippo_spawn_timer = 0  # Thời gian chờ để spawn quái mới (ms)
hippo_spawn_delay = 1200  # ms, chỉnh lớn hơn để quái xuất hiện thưa hơn

def draw_stage_clear():
    font = pygame.font.Font(None, 60)
    text = font.render("STAGE CLEAR!", True, YELLOW)
    screen.blit(text, (WIDTH//2 - text.get_width()//2, HEIGHT//2 - 120))
    # Vẽ nút Next
    pygame.draw.rect(screen, GREEN, (WIDTH//2 - 120, HEIGHT//2, 100, 50))
    next_text = pygame.font.Font(None, 36).render("Next", True, WHITE)
    screen.blit(next_text, (WIDTH//2 - 100, HEIGHT//2 + 10))
    # Vẽ nút Back
    pygame.draw.rect(screen, RED, (WIDTH//2 + 20, HEIGHT//2, 100, 50))
    back_text = pygame.font.Font(None, 36).render("Back", True, WHITE)
    screen.blit(back_text, (WIDTH//2 + 45, HEIGHT//2 + 10))

def draw_waiting():
    screen.fill((10, 10, 30))
    font = pygame.font.Font(None, 60)
    text = font.render("Sentient Shooter", True, YELLOW)
    screen.blit(text, (WIDTH//2 - text.get_width()//2, HEIGHT//2 - 60))
    font2 = pygame.font.Font(None, 36)
    text2 = font2.render("Press ENTER to Start", True, WHITE)
    screen.blit(text2, (WIDTH//2 - text2.get_width()//2, HEIGHT//2 + 20))

def draw_game_over():
    screen.fill((30, 0, 0))
    font = pygame.font.Font(None, 80)
    text = font.render("GAME OVER", True, RED)
    screen.blit(text, (WIDTH//2 - text.get_width()//2, HEIGHT//2 - 120))
    font2 = pygame.font.Font(None, 48)
    score_text = font2.render(f"Score: {score}", True, YELLOW)
    screen.blit(score_text, (WIDTH//2 - score_text.get_width()//2, HEIGHT//2 - 40))
    # Nút chơi lại
    pygame.draw.rect(screen, GREEN, (WIDTH//2 - 120, HEIGHT//2 + 40, 100, 50))
    again_text = pygame.font.Font(None, 36).render("Again", True, WHITE)
    screen.blit(again_text, (WIDTH//2 - 110, HEIGHT//2 + 55))
    # Nút thoát
    pygame.draw.rect(screen, RED, (WIDTH//2 + 20, HEIGHT//2 + 40, 100, 50))
    quit_text = pygame.font.Font(None, 36).render("Exit", True, WHITE)
    screen.blit(quit_text, (WIDTH//2 + 45, HEIGHT//2 + 55))

while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        if game_state == "waiting":
            if event.type == pygame.KEYDOWN and event.key == pygame.K_RETURN:
                # Bắt đầu lại game
                level = 1
                player, bullets, enemy_bullets, hippos, powerups, multi_bullet_powerups, explosions, healthups, shieldups, score, level, slow_motion, boss, boss_timer, boss_spawned = init_game(level)
                game_state = "playing"
                level_start_time = time.time()
                boss_dead_fall = False
        elif game_state == "stage_clear":
            if not boss_dead_fall:  # Chỉ cho chọn khi boss đã rơi xong
                if event.type == pygame.MOUSEBUTTONDOWN:
                    mx, my = pygame.mouse.get_pos()
                    # Next
                    if WIDTH//2 - 120 <= mx <= WIDTH//2 - 20 and HEIGHT//2 <= my <= HEIGHT//2 + 50:
                        level += 1
                        level_start_time = time.time()
                        current_health = player.health
                        current_weapon = player.weapon_type
                        current_multi = player.multi_bullet
                        player, bullets, enemy_bullets, hippos, powerups, multi_bullet_powerups, explosions, healthups, shieldups, score, level, slow_motion, boss, boss_timer, boss_spawned = init_game(level)
                        player.health = player.max_health
                        player.set_weapon(current_weapon)
                        player.multi_bullet = current_multi
                        hippo_count = 2 if level == 1 else 2 + level
                        hippos = [Hippo(level) for _ in range(hippo_count)]
                        boss = None
                        boss_spawned = False
                        boss_dead_fall = False
                        game_state = "playing"
                    # Back
                    elif WIDTH//2 + 20 <= mx <= WIDTH//2 + 120 and HEIGHT//2 <= my <= HEIGHT//2 + 50:
                        game_state = "waiting"

        elif game_state == "playing":
            if event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
                bullets.extend(player.shoot())
        elif game_state == "game_over":
            if event.type == pygame.MOUSEBUTTONDOWN:
                mx, my = pygame.mouse.get_pos()
                # Chơi lại
                if WIDTH//2 - 120 <= mx <= WIDTH//2 - 20 and HEIGHT//2 + 40 <= my <= HEIGHT//2 + 90:
                    level = 1
                    player, bullets, enemy_bullets, hippos, powerups, multi_bullet_powerups, explosions, healthups, shieldups, score, level, slow_motion, boss, boss_timer, boss_spawned = init_game(level)
                    hippos = [Hippo(1) for _ in range(3)]
                    game_state = "playing"
                    level_start_time = time.time()
                # Thoát
                elif WIDTH//2 + 20 <= mx <= WIDTH//2 + 120 and HEIGHT//2 + 40 <= my <= HEIGHT//2 + 90:
                    running = False

    if game_state == "waiting":
        draw_waiting()
        pygame.display.flip()
        clock.tick(60)
        continue

    if game_state == "stage_clear":
        draw_stage_clear()
        pygame.display.flip()
        clock.tick(60)
        continue

    if game_state == "game_over":
        draw_game_over()
        pygame.display.flip()
        clock.tick(60)
        continue

    # ...rest of game logic...

    if game_state == "playing":
        # Background scroll
        bg_y += 2
        if bg_y >= HEIGHT:
            bg_y = 0
        screen.blit(background, (0, bg_y))
        screen.blit(background, (0, bg_y - HEIGHT))

        # Player movement
        keys = pygame.key.get_pressed()
        player.move(keys)

        # Slow motion
        slow_factor = 0.5 if slow_motion > 0 else 1.0
        if slow_motion > 0:
            slow_motion -= 1

        # Bullets update
        for bullet in bullets[:]:
            bullet.move()
            if bullet.y < 0:
                bullets.remove(bullet)

        for bullet in enemy_bullets[:]:
            bullet.move(slow_factor)
            if bullet.y > HEIGHT:
                enemy_bullets.remove(bullet)
            elif player.x < bullet.x < player.x + player.width and player.y < bullet.y < player.y + player.height:
                enemy_bullets.remove(bullet)
                player.health -= 10

        # Kiểm tra spawn boss (sau 15 giây)
        if not boss_spawned and time.time() - level_start_time > 30:
            boss = Boss(level)
            boss_spawned = True
            boss_timer = time.time()
            hippos.clear()

        # Boss logic
        if boss and boss_spawned:
            if boss_dead_fall:
                # Boss rơi xuống
                boss.y += boss_fall_speed
                if boss.y > HEIGHT:
                    boss_dead_fall = False
                    game_state = "stage_clear"
                else:
                    boss.draw()
            else:
                boss.move()
                boss_bullets = boss.shoot()
                enemy_bullets.extend(boss_bullets)
                
                # Kiểm tra collision với boss
                for bullet in bullets[:]:
                    if (boss.x < bullet.x < boss.x + boss.width and 
                        boss.y < bullet.y < boss.y + boss.height):
                        bullets.remove(bullet)
                        boss.health -= bullet.damage  # Sử dụng damage của đạn
                        explosions.append(Explosion(int(bullet.x), int(bullet.y), size=20, life=10))
                        if boss.health <= 0:
                            explosions.append(Explosion(boss.x + boss.width//2, boss.y + boss.height//2, size=50, life=20))
                            score += 100
                            boss_dead_fall = True
                            boss_fall_y = boss.y
                            break

        # Hippos (chỉ khi không có boss)
        if not boss_spawned:
            # Spawn hippo mới nếu thiếu và đủ delay
            current_time = pygame.time.get_ticks()
            if len(hippos) < (2 if level == 1 else 2 + (level // 3)):
                if hippo_spawn_timer == 0 or current_time - hippo_spawn_timer > hippo_spawn_delay:
                    hippos.append(Hippo(level))
                    hippo_spawn_timer = current_time

            for hippo in hippos[:]:
                enemy_bullet = hippo.move(slow_factor)
                if enemy_bullet:
                    enemy_bullets.append(enemy_bullet)
                if hippo.y > HEIGHT:
                    hippos.remove(hippo)
                    # Không spawn ngay lập tức, sẽ spawn ở trên nhờ timer
                # Va chạm giữa hippo và player
                if (
                    player.x < hippo.x + hippo.width and
                    player.x + player.width > hippo.x and
                    player.y < hippo.y + hippo.height and
                    player.y + player.height > hippo.y
                ):
                    player.health -= 20
                    explosions.append(Explosion(int(player.x + player.width // 2), int(player.y + player.height // 2), size=30, life=12))
                    hippos.remove(hippo)
                    # Không spawn ngay lập tức, sẽ spawn ở trên nhờ timer
                for bullet in bullets[:]:
                    if hippo.x < bullet.x < hippo.x + hippo.width and hippo.y < bullet.y < hippo.y + hippo.height:
                        bullets.remove(bullet)
                        hippo.health -= bullet.damage
                        explosions.append(Explosion(int(bullet.x), int(bullet.y), size=14, life=8))
                        if hippo.health <= 0:
                            if hippo in hippos:
                                hippos.remove(hippo)
                            explosions.append(Explosion(hippo.x, hippo.y))
                            score += 10
                            # Giảm tỷ lệ rơi item nếu đang có multi-bullet x2/x3
                            if player.multi_bullet == 1:
                                if random.random() < 0.22:  # Tăng từ 0.15 lên 0.22 (hoặc cao hơn nếu muốn)
                                    powerups.append(PowerUp(hippo.x, hippo.y))
                                elif random.random() < 0.18:
                                    multi_bullet_powerups.append(MultiBulletPowerUp(hippo.x, hippo.y))
                                elif random.random() < 0.07:
                                    healthups.append(HealthUp(hippo.x, hippo.y))
                                elif random.random() < 0.05:
                                    shieldups.append(ShieldUp(hippo.x, hippo.y))
                            else:
                                if random.random() < 0.08:  # Tăng từ 0.05 lên 0.08 (hoặc cao hơn nếu muốn)
                                    powerups.append(PowerUp(hippo.x, hippo.y))
                                elif random.random() < 0.07:
                                    multi_bullet_powerups.append(MultiBulletPowerUp(hippo.x, hippo.y))
                                elif random.random() < 0.025:
                                    healthups.append(HealthUp(hippo.x, hippo.y))
                                elif random.random() < 0.025:
                                    shieldups.append(ShieldUp(hippo.x, hippo.y))
                            hippos.append(Hippo(level))

        # Powerups
        for p in powerups[:]:
            p.move()
            if p.y > HEIGHT:
                powerups.remove(p)
            # Cải thiện collision detection - kiểm tra overlap giữa player và item
            elif (player.x < p.x + 80 and player.x + player.width > p.x and 
                  player.y < p.y + 80 and player.y + player.height > p.y):
                # Đổi súng và tạo hiệu ứng
                player.set_weapon(p.weapon_type)
                explosions.append(Explosion(int(p.x + 40), int(p.y + 40), size=20, life=10))
                powerups.remove(p)

        # Multi-bullet Powerups
        for mb in multi_bullet_powerups[:]:
            mb.move()
            if mb.y > HEIGHT:
                multi_bullet_powerups.remove(mb)
            # Collision detection với multi-bullet powerup
            elif (player.x < mb.x + 80 and player.x + player.width > mb.x and 
                  player.y < mb.y + 80 and player.y + player.height > mb.y):
                # Tăng multi-bullet
                old_multi = player.multi_bullet
                player.multi_bullet = min(3, player.multi_bullet + 1)  # Tối đa 3 đạn
                print(f"Multi-bullet tăng từ {old_multi} lên {player.multi_bullet}")
                explosions.append(Explosion(int(mb.x + 40), int(mb.y + 40), size=20, life=10))
                multi_bullet_powerups.remove(mb)

        # Xử lý Health-up và Shield-up
        for h in healthups[:]:
            h.move()
            if h.y > HEIGHT:
                healthups.remove(h)
            elif (player.x < h.x + 48 and player.x + player.width > h.x and 
                  player.y < h.y + 48 and player.y + player.height > h.y):
                player.health = min(player.max_health, player.health + 40)  # Cộng máu, tối đa max_health
                explosions.append(Explosion(int(h.x + 24), int(h.y + 24), size=20, life=10))
                healthups.remove(h)

        for s in shieldups[:]:
            s.move()
            if s.y > HEIGHT:
                shieldups.remove(s)
            elif (player.x < s.x + 48 and player.x + player.width > s.x and 
                  player.y < s.y + 48 and player.y + player.height > s.y):
                player.shield += 30  # Cộng khiên, bạn có thể điều chỉnh số này
                explosions.append(Explosion(int(s.x + 24), int(s.y + 24), size=20, life=10))
                shieldups.remove(s)

        # Draw
        player.draw()
        for b in bullets:
            b.draw()
        for eb in enemy_bullets:
            eb.draw()
        for h in hippos:
            h.draw()
        for p in powerups:
            p.draw()
        for mb in multi_bullet_powerups:
            mb.draw()
        for h in healthups:
            h.draw()
        for s in shieldups:
            s.draw()
        for e in explosions[:]:
            e.draw()
            if e.life <= 0:
                explosions.remove(e)
        
        # Vẽ boss nếu còn sống hoặc đang rơi
        if boss and boss_spawned and not boss_dead_fall:
            boss.draw()

        # UI
        # font = pygame.font.Font(None, 36)
        # score_text = font.render(f"Score: {score}", True, WHITE)
        # health_text = font.render(f"Health: {player.health}", True, WHITE)
        # level_text = font.render(f"Level: {level}", True, WHITE)
        # weapon_text = font.render(f"Weapon: {player.weapon_type}", True, WHITE)

        # Multi đẹp hơn
        # multi_font = pygame.font.Font(None, 44)
        # multi_color = (0, 255, 255) if player.multi_bullet == 2 else (255, 0, 255) if player.multi_bullet == 3 else WHITE
        # multi_text = multi_font.render(f"×{player.multi_bullet}", True, multi_color)
        # multi_label = font.render("Multi:", True, WHITE)

        # Vẽ UI
        # screen.blit(score_text, (10, 10))
        # screen.blit(health_text, (10, 50))
        # screen.blit(level_text, (10, 90))
        # screen.blit(weapon_text, (10, 130))
        # screen.blit(multi_label, (10, 170))
        # screen.blit(multi_text, (110, 165))  # Đặt Multi nổi bật hơn

        # ==== UI GÓC TRÁI NHỎ GỌN ====
        ui_width, ui_height = 170, 140
        ui_x, ui_y = 12, 12
        ui_radius = 18

        # Khung nền bán trong suốt bo góc
        ui_surface = pygame.Surface((ui_width, ui_height), pygame.SRCALPHA)
        pygame.draw.rect(ui_surface, (20, 20, 40, 180), (0, 0, ui_width, ui_height), border_radius=ui_radius)
        pygame.draw.rect(ui_surface, (80, 80, 120, 80), (0, 0, ui_width, ui_height), width=2, border_radius=ui_radius)
        screen.blit(ui_surface, (ui_x, ui_y))

        # Font nhỏ gọn
        font = pygame.font.Font(None, 28)
        font_bold = pygame.font.Font(None, 32)
        multi_font = pygame.font.Font(None, 36)

        # Thông tin
        screen.blit(font_bold.render(f"Score: ", True, WHITE), (ui_x + 12, ui_y + 10))
        screen.blit(font.render(f"{score}", True, YELLOW), (ui_x + 80, ui_y + 10))

        screen.blit(font_bold.render(f"HP: ", True, WHITE), (ui_x + 12, ui_y + 38))
        screen.blit(font.render(f"{player.health}", True, GREEN), (ui_x + 60, ui_y + 38))

        screen.blit(font_bold.render(f"Lv: ", True, WHITE), (ui_x + 12, ui_y + 64))
        screen.blit(font.render(f"{level}", True, (0, 200, 255)), (ui_x + 60, ui_y + 64))

        screen.blit(font_bold.render(f"Wpn: ", True, WHITE), (ui_x + 12, ui_y + 90))
        screen.blit(font.render(f"{player.weapon_type}", True, ORANGE), (ui_x + 70, ui_y + 90))

        # Multi cùng dòng, nổi bật
        multi_color = (0, 255, 255) if player.multi_bullet == 2 else (255, 0, 255) if player.multi_bullet == 3 else WHITE
        multi_text = multi_font.render(f"×{player.multi_bullet}", True, multi_color)
        screen.blit(font_bold.render("Multi:", True, WHITE), (ui_x + 12, ui_y + 116))
        screen.blit(multi_text, (ui_x + 80, ui_y + 112))
        
        # Hiển thị thông tin boss
        # if boss_spawned and boss:
        #     time_left = 30 - (time.time() - boss_timer)
        #     if time_left > 0:
        #         boss_time_text = font.render(f"Boss Time: {int(time_left)}s", True, RED)
        #         screen.blit(boss_time_text, (WIDTH - 200, 10))
        #     else:
        #         boss_time_text = font.render("TIME UP!", True, RED)
        #         screen.blit(boss_time_text, (WIDTH - 200, 10))
        #         # Chỉ hiện thời gian tới khi boss xuất hiện (30 giây)

        if not boss_spawned:
            time_until_boss = 30 - (time.time() - level_start_time)
            if time_until_boss > 0:
                boss_warning_text = font.render(f"Boss in: {int(time_until_boss)}s", True, YELLOW)
                screen.blit(boss_warning_text, (WIDTH - 200, 10))
        #     time_until_boss = 15 - (time.time() - level_start_time)
        #     if time_until_boss > 0:
        #         boss_warning_text = font.render(f"Boss in: {int(time_until_boss)}s", True, YELLOW)
        #         screen.blit(boss_warning_text, (WIDTH - 200, 10))
        
        # Hiển thị hướng dẫn điều khiển
        controls_font = pygame.font.Font(None, 24)
        controls_text = controls_font.render("WASD/Arrow Keys: Move | SPACE: Shoot", True, WHITE)
        screen.blit(controls_text, (10, HEIGHT - 30))

        if player.health <= 0:
            game_state = "game_over"

    elif game_state == "stage_clear":
        # Dừng tất cả hoạt động game
        player.speed = 0
        screen.fill((50, 50, 50))
        # Nếu boss đang rơi thì chỉ vẽ boss rơi, chưa cho chọn Next/Back
        if boss_dead_fall:
            boss.draw()
        else:
            draw_stage_clear()

    elif game_state == "waiting":
        # Dừng tất cả hoạt động game
        player.speed = 0
        # Vẽ background xám
        screen.fill((10, 10, 30))
        # Vẽ tiêu đề game
        font = pygame.font.Font(None, 60)
        text = font.render("O Shooter", True, YELLOW)
        screen.blit(text, (WIDTH//2 - text.get_width()//2, HEIGHT//2 - 60))
        # Vẽ hướng dẫn bắt đầu
        font2 = pygame.font.Font(None, 36)
        text2 = font2.render("Press ENTER to Start", True, WHITE)
        screen.blit(text2, (WIDTH//2 - text2.get_width()//2, HEIGHT//2 + 20))

    elif game_state == "game_over":
        # Dừng tất cả hoạt động game
        player.speed = 0
        # Vẽ background đỏ
        screen.fill((30, 0, 0))
        # Vẽ chữ "GAME OVER"
        draw_game_over()

    pygame.display.flip()
    clock.tick(60)

pygame.quit()
