import pygame
import os
import random
import sys
import math
from enum import Enum
from typing import List, Optional

# 初始化 Pygame
pygame.init()

# 游戏配置
SCREEN_WIDTH = 1024
SCREEN_HEIGHT = 768
FPS = 60

def _resolve_examples_data_dir():
    try:
        import pygame.examples as pg_examples
        base = os.path.dirname(pg_examples.__file__)
        data_dir = os.path.join(base, "data")
        return data_dir if os.path.isdir(data_dir) else None
    except Exception:
        return None

def _find_sound_path(preferred_dir: str, filename: str, fallback_dir: str, fallback_candidates=None):
    # 1) 项目 assets/sounds 优先
    try:
        if preferred_dir and filename:
            p = os.path.join(preferred_dir, filename)
            if os.path.isfile(p):
                print(f"[SFX] Using asset: {p}")
                return p
    except Exception:
        pass

    # 2) pygame.examples.data 回退
    try:
        if fallback_dir:
            # 2.1 优先同名
            same = os.path.join(fallback_dir, filename)
            if os.path.isfile(same):
                print(f"[SFX] Fallback to examples: {same}")
                return same
            # 2.2 候选名匹配
            if fallback_candidates:
                for cand in fallback_candidates:
                    c = os.path.join(fallback_dir, cand)
                    if os.path.isfile(c):
                        print(f"[SFX] Fallback candidate: {c}")
                        return c
            # 2.3 任意 .wav 兜底
            try:
                for f in os.listdir(fallback_dir):
                    if f.lower().endswith('.wav'):
                        c = os.path.join(fallback_dir, f)
                        print(f"[SFX] Fallback any wav: {c}")
                        return c
            except Exception:
                pass
    except Exception:
        pass

    print(f"[SFX] Not found: {filename}")
    return None

# 自动定义音效路径（优先项目 assets/sounds，其次 pygame.examples.data）
_ASSETS_SOUNDS_DIR = os.path.join(os.path.dirname(__file__), 'assets', 'sounds')
_EXAMPLES_DATA_DIR = _resolve_examples_data_dir()

SND_POP_PATH = _find_sound_path(
    _ASSETS_SOUNDS_DIR, 'pop.wav', _EXAMPLES_DATA_DIR,
    fallback_candidates=['pop.wav', 'boom.wav', 'laser.wav']
)
SND_DROP_PATH = _find_sound_path(
    _ASSETS_SOUNDS_DIR, 'drop.wav', _EXAMPLES_DATA_DIR,
    fallback_candidates=['drop.wav', 'house_lo.wav', 'drum.wav']
)
SND_LEVEL_CLEAR_PATH = _find_sound_path(
    _ASSETS_SOUNDS_DIR, 'level_clear.wav', _EXAMPLES_DATA_DIR,
    fallback_candidates=['level_clear.wav', 'secosmic_lo.wav', 'house_lo.wav']
)
SND_WIN_PATH = _find_sound_path(
    _ASSETS_SOUNDS_DIR, 'win.wav', _EXAMPLES_DATA_DIR,
    fallback_candidates=['win.wav', 'secosmic_lo.wav', 'house_lo.wav']
)
SND_BGM_PATH = _find_sound_path(
    _ASSETS_SOUNDS_DIR, 'bgm.wav', _EXAMPLES_DATA_DIR,
    fallback_candidates=['bgm.wav', 'secosmic_lo.wav', 'house_lo.wav']
)

# 第二段循环背景音乐，尽量与第一段不同
SND_BGM2_PATH = _find_sound_path(
    _ASSETS_SOUNDS_DIR, 'bgm2.wav', _EXAMPLES_DATA_DIR,
    fallback_candidates=['bgm2.wav', 'house_lo.wav', 'secosmic_lo.wav']
)

def _ensure_unique_drop_sound(drop_path: str, all_other_paths: set, assets_dir: str, fallback_dir: str) -> str:
    """确保落地音效不与任何其他音效重复"""
    try:
        # 如果当前路径不与其他音效重复，直接返回
        if drop_path and drop_path not in all_other_paths:
            return drop_path
        
        # 需要更换，优先从项目assets中寻找不同的文件
        if assets_dir and os.path.isdir(assets_dir):
            for f in os.listdir(assets_dir):
                if f.lower().endswith('.wav'):
                    cand = os.path.join(assets_dir, f)
                    if cand not in all_other_paths:
                        print(f"[SFX] Drop changed to avoid duplicates: {cand}")
                        return cand
        
        # 从回退目录寻找不同的文件
        if fallback_dir and os.path.isdir(fallback_dir):
            for f in os.listdir(fallback_dir):
                if f.lower().endswith('.wav'):
                    cand = os.path.join(fallback_dir, f)
                    if cand not in all_other_paths:
                        print(f"[SFX] Drop changed to avoid duplicates (fallback): {cand}")
                        return cand
        
        # 如果都找不到，打印警告但返回原路径
        print(f"[SFX] Warning: Could not find unique drop sound, using: {drop_path}")
    except Exception as e:
        print(f"[SFX] Error ensuring unique drop sound: {e}")
    
    return drop_path

# 确保落地音效不与任何其他音效重复
_all_sound_paths = set([p for p in [
    SND_POP_PATH, SND_LEVEL_CLEAR_PATH, SND_WIN_PATH, 
    SND_BGM_PATH, SND_BGM2_PATH
] if p])
SND_DROP_PATH = _ensure_unique_drop_sound(
    SND_DROP_PATH, _all_sound_paths, _ASSETS_SOUNDS_DIR, _EXAMPLES_DATA_DIR
)

# 颜色定义（马卡龙色系，低饱和度）
COLORS = {
    'SKY_BLUE': (173, 216, 230),  # 浅天蓝色
    'GRASS_GREEN': (152, 251, 152),  # 浅绿色
    'WHITE': (255, 255, 255),
    'BLACK': (64, 64, 64),  # 深灰色替代纯黑
    'RED': (255, 105, 135),  # 粉红色
    'PINK': (255, 182, 193),  # 浅粉色
    'YELLOW': (255, 223, 186),  # 浅黄色
    'GREEN': (176, 224, 230),  # 浅青色
    'BLUE': (173, 216, 230),  # 浅蓝色
    'ORANGE': (255, 218, 185),  # 浅橙色
    'TRANSPARENT_BG': (0, 0, 0, 180),
    'HEART_PINK': (255, 182, 193)  # 桃心粉色
}

# UI 辅助绘制函数（仅影响界面外观，不改变游戏逻辑）
def draw_vertical_gradient(surface: pygame.Surface, top_color, bottom_color):
    height = surface.get_height()
    width = surface.get_width()
    for y in range(height):
        ratio = y / max(1, height - 1)
        r = int(top_color[0] + (bottom_color[0] - top_color[0]) * ratio)
        g = int(top_color[1] + (bottom_color[1] - top_color[1]) * ratio)
        b = int(top_color[2] + (bottom_color[2] - top_color[2]) * ratio)
        pygame.draw.line(surface, (r, g, b), (0, y), (width, y))

def draw_shadowed_text(surface: pygame.Surface, font: pygame.font.Font, text: str, color, center):
    shadow_offset = (2, 2)
    shadow_color = (0, 0, 0)
    text_surface = font.render(text, True, color)
    shadow_surface = font.render(text, True, shadow_color)
    rect = text_surface.get_rect(center=center)
    shadow_rect = shadow_surface.get_rect(center=(center[0] + shadow_offset[0], center[1] + shadow_offset[1]))
    surface.blit(shadow_surface, shadow_rect)
    surface.blit(text_surface, rect)
    return rect

def draw_rounded_panel(surface: pygame.Surface, rect: pygame.Rect, fill_color, border_color=None, border_width=0, radius=16, shadow=False):
    if shadow:
        shadow_rect = rect.copy()
        shadow_rect.topleft = (rect.left + 6, rect.top + 6)
        pygame.draw.rect(surface, (0, 0, 0, 60), shadow_rect, border_radius=radius)
    pygame.draw.rect(surface, fill_color, rect, border_radius=radius)
    if border_color and border_width > 0:
        pygame.draw.rect(surface, border_color, rect, border_width, border_radius=radius)

# 气球颜色列表
BALLOON_COLORS = [
    COLORS['RED'],
    COLORS['PINK'],
    COLORS['YELLOW'],
    COLORS['GREEN'],
    COLORS['BLUE'],
    COLORS['ORANGE']
]

# 游戏状态
class GameState(Enum):
    TITLE = 1
    PLAYING = 2
    LEVEL_COMPLETE = 3
    LEVEL_FAILED = 4
    GAME_OVER = 5

# 关卡配置（下落时间，单位为秒）
LEVEL_CONFIG = [
    {'balloons': 20, 'time': 8.0},
    {'balloons': 20, 'time': 7.5},
    {'balloons': 20, 'time': 7.0},
    {'balloons': 20, 'time': 6.0},
    {'balloons': 20, 'time': 5.5},
    {'balloons': 20, 'time': 5.0},
    {'balloons': 20, 'time': 4.5},
    {'balloons': 20, 'time': 4.0},
    {'balloons': 20, 'time': 3.5},
    {'balloons': 20, 'time': 3.0},
]

class Balloon:
    def __init__(self, x: int, letter: str, speed: float):
        self.x = x
        self.y = -50  # 从屏幕外开始
        self.letter = letter.upper()
        self.speed = speed
        self.active = True
        self.radius = 40
        self.color = random.choice(BALLOON_COLORS)
        self.string_y = self.y + self.radius + 20
        
    def update(self, dt: float):
        if self.active:
            self.y += self.speed * dt
            self.string_y = self.y + self.radius + 20
            
    def draw(self, screen: pygame.Surface, font: pygame.font.Font):
        if not self.active:
            return
            
        # 绘制气球轮廓提升对比度
        outline_rect = (self.x - self.radius - 2, self.y - self.radius - 2, self.radius * 2 + 4, self.radius * 2 + 4)
        pygame.draw.ellipse(screen, (255, 255, 255), outline_rect)
        pygame.draw.ellipse(screen, (0, 0, 0), outline_rect, 2)
        # 绘制气球主体（椭圆）
        pygame.draw.ellipse(screen, self.color,
                          (self.x - self.radius, self.y - self.radius,
                           self.radius * 2, self.radius * 2))
        
        # 绘制绳子
        pygame.draw.line(screen, COLORS['BLACK'],
                        (self.x, self.y + self.radius),
                        (self.x, self.string_y),
                        3)
        
        # 绘制字母（带阴影，提升可读性）
        shadow = font.render(self.letter, True, (0, 0, 0))
        shadow_rect = shadow.get_rect(center=(self.x + 2, self.y + 2))
        screen.blit(shadow, shadow_rect)
        text_surface = font.render(self.letter, True, COLORS['WHITE'])
        text_rect = text_surface.get_rect(center=(self.x, self.y))
        screen.blit(text_surface, text_rect)
        
        # 绘制气球高光（移到最后，使用半透明，且位置不影响字母）
        highlight_radius = self.radius * 0.25
        # 高光位置移到右上角，不遮挡字母
        highlight_surface = pygame.Surface((int(highlight_radius * 2), int(highlight_radius * 2)), pygame.SRCALPHA)
        pygame.draw.circle(highlight_surface, (255, 255, 255, 120),
                          (int(highlight_radius), int(highlight_radius)),
                          int(highlight_radius))
        highlight_pos = (int(self.x + self.radius * 0.2), int(self.y - self.radius * 0.3))
        screen.blit(highlight_surface, 
                   (highlight_pos[0] - int(highlight_radius), 
                    highlight_pos[1] - int(highlight_radius)))
        
    def check_collision(self, letter: str) -> bool:
        if not self.active:
            return False
        return self.letter == letter.upper()
    
    def is_grounded(self, ground_y: int) -> bool:
        return self.y + self.radius >= ground_y

class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("气球打字大作战 🎈")
        # 确保窗口获得焦点以便接收键盘输入
        pygame.event.set_grab(False)  # 不锁定鼠标
        # 启用键盘重复（按住键时重复触发）
        pygame.key.set_repeat(100, 30)  # 初始延迟100ms，之后每30ms重复
        self.clock = pygame.time.Clock()
        
        # 加载字体（优先使用支持中文的字体）
        font_names = [
            "C:/Windows/Fonts/msyh.ttc",  # 微软雅黑
            "C:/Windows/Fonts/simhei.ttf",  # 黑体
            "C:/Windows/Fonts/simsun.ttc",  # 宋体
            "C:/Windows/Fonts/comic.ttf",   # Comic Sans（不支持中文但可以fallback）
        ]
        
        font_loaded = False
        for font_name in font_names:
            try:
                self.title_font = pygame.font.Font(font_name, 72)
                self.game_font = pygame.font.Font(font_name, 48)
                self.info_font = pygame.font.Font(font_name, 32)
                self.button_font = pygame.font.Font(font_name, 24)
                font_loaded = True
                break
            except:
                continue
        
        if not font_loaded:
            # 使用系统默认字体（可能不支持中文）
            self.title_font = pygame.font.Font(None, 72)
            self.game_font = pygame.font.Font(None, 48)
            self.info_font = pygame.font.Font(None, 32)
            self.button_font = pygame.font.Font(None, 24)
        
        self.state = GameState.TITLE
        self.current_level = 1
        self.score = 0
        self.hearts = 3
        self.total_balloons_shot = 0
        self.total_balloons = 0
        
        self.balloons: List[Balloon] = []
        self.balloons_created = 0
        self.balloons_target = 20
        
        self.last_balloon_time = 0
        self.balloon_spawn_interval = 1000  # 毫秒
        
        self.level_stats = {
            'shot': 0,
            'total': 0
        }
        
        # 键盘处理状态（防止重复触发）
        self.last_key_states = {}
        
        # 输入法检测：记录最近一次按键时间
        self.last_keypress_time = None  # 最近一次收到KEYDOWN事件的时间（毫秒）
        # 输入法提示跟踪变量
        self.last_valid_input_time = None  # 最近一次有效 ASCII 字符输入时间（毫秒）
        self.last_invalid_input_time = None  # 最近一次输入法拦截（无效输入）时间（毫秒）
        self.show_input_hint = False  # 是否显示输入法提示
        
        # 音效初始化（可选）
        self.sounds_enabled = True
        try:
            pygame.mixer.init()
        except:
            self.sounds_enabled = False
        # 启用文本输入（用于接收 TEXTINPUT/TEXTEDITING 事件，帮助识别输入法状态）
        try:
            pygame.key.start_text_input()
        except:
            pass
        
        # 预加载音效
        self.snd_pop = None
        self.snd_drop = None
        self.snd_level_clear = None
        self.snd_win = None
        self.snd_bgm2 = None
        self.bgm2_channel = None
        if self.sounds_enabled:
            try:
                self.snd_pop = pygame.mixer.Sound(SND_POP_PATH)
            except:
                self.snd_pop = None
            try:
                self.snd_drop = pygame.mixer.Sound(SND_DROP_PATH)
            except:
                self.snd_drop = None
            try:
                self.snd_level_clear = pygame.mixer.Sound(SND_LEVEL_CLEAR_PATH)
            except:
                self.snd_level_clear = None
            try:
                self.snd_win = pygame.mixer.Sound(SND_WIN_PATH)
            except:
                self.snd_win = None

            # 背景音乐（循环播放）
            try:
                if SND_BGM_PATH:
                    pygame.mixer.music.load(SND_BGM_PATH)
                    pygame.mixer.music.play(-1)
                    print(f"[BGM] Playing loop: {SND_BGM_PATH}")
                else:
                    print("[BGM] No BGM path resolved.")
            except Exception as e:
                print(f"[BGM] Failed to start: {e}")

            # 第二段背景音乐：用 Sound 在独立通道循环（低音量，不影响音效通道）
            try:
                if SND_BGM2_PATH:
                    self.snd_bgm2 = pygame.mixer.Sound(SND_BGM2_PATH)
                    # 寻找空闲通道，不占用 music 通道
                    self.bgm2_channel = pygame.mixer.find_channel()
                    if self.bgm2_channel:
                        self.bgm2_channel.set_volume(0.25)
                        self.bgm2_channel.play(self.snd_bgm2, loops=-1)
                        print(f"[BGM2] Playing loop on channel: {SND_BGM2_PATH}")
                    else:
                        print("[BGM2] No free channel for bgm2.")
                else:
                    print("[BGM2] No BGM2 path resolved.")
            except Exception as e:
                print(f"[BGM2] Failed to start: {e}")
        
    def reset_level(self):
        self.balloons = []
        self.balloons_created = 0
        self.balloons_target = LEVEL_CONFIG[self.current_level - 1]['balloons']
        self.last_balloon_time = pygame.time.get_ticks()
        self.level_stats = {
            'shot': 0,
            'total': 0
        }
        # 重置键盘状态
        self.last_key_states = {}
        # 重置输入法提示状态
        self.last_valid_input_time = None
        self.last_invalid_input_time = None
        self.show_input_hint = False
        
    def calculate_balloon_speed(self) -> float:
        """根据关卡配置计算气球下落速度"""
        if self.current_level > len(LEVEL_CONFIG):
            return 100
        config = LEVEL_CONFIG[self.current_level - 1]
        total_distance = SCREEN_HEIGHT - 150 + 50  # 从屏幕外到地面
        speed = total_distance / config['time']  # 像素/秒
        return speed
        
    def spawn_balloon(self):
        if self.balloons_created >= self.balloons_target:
            return
            
        current_time = pygame.time.get_ticks()
        if current_time - self.last_balloon_time >= self.balloon_spawn_interval:
            x = random.randint(80, SCREEN_WIDTH - 80)
            letter = chr(random.randint(65, 90))  # A-Z
            speed = self.calculate_balloon_speed()
            
            balloon = Balloon(x, letter, speed)
            self.balloons.append(balloon)
            self.balloons_created += 1
            self.level_stats['total'] += 1
            self.total_balloons += 1
            
            self.last_balloon_time = current_time
            self.balloon_spawn_interval = random.randint(500, 1000)
            
    def handle_key_input(self, key: str):
        if self.state != GameState.PLAYING:
            return
            
        if not key or len(key) == 0:
            return
            
        key_upper = key.upper().strip()
        if not key_upper or not key_upper.isalpha() or len(key_upper) != 1:
            return
            
        ground_y = SCREEN_HEIGHT - 100
        
        # 遍历所有气球，找到匹配的
        hit_balloon = None
        min_distance = float('inf')
        
        for balloon in self.balloons:
            if not balloon.active:
                continue
                
            # 检查字母是否匹配
            if balloon.letter == key_upper:
                # 检查气球是否在合理的位置（放宽条件）
                # 只要气球还在屏幕上或刚进入屏幕，就可以击中
                if balloon.y > -100 and balloon.y < SCREEN_HEIGHT:
                    # 优先击中最靠下的气球（更接近玩家视线）
                    if balloon.y < min_distance:
                        hit_balloon = balloon
                        min_distance = balloon.y
        
        # 如果击中气球，处理得分和状态
        if hit_balloon:
            hit_balloon.active = False
            self.score += 10
            self.level_stats['shot'] += 1
            self.total_balloons_shot += 1
            # 播放击中音效
            if self.sounds_enabled and self.snd_pop:
                try:
                    self.snd_pop.play()
                except:
                    pass
                
    def check_balloon_grounded(self):
        ground_y = SCREEN_HEIGHT - 100
        for balloon in self.balloons:
            # 只检查一次，气球落地后立即标记为已处理
            if balloon.active and balloon.is_grounded(ground_y):
                balloon.active = False
                self.hearts -= 1
                # 播放落地音效
                if self.sounds_enabled and self.snd_drop:
                    try:
                        self.snd_drop.play()
                    except:
                        pass
                        
    def check_level_complete(self):
        if self.balloons_created >= self.balloons_target:
            all_processed = True
            for balloon in self.balloons:
                if balloon.active:
                    all_processed = False
                    break
            
            if all_processed:
                if self.hearts > 0:
                    if self.current_level >= 10:
                        self.state = GameState.GAME_OVER
                        # 播放胜利音效
                        if self.sounds_enabled and self.snd_win:
                            try:
                                self.snd_win.play()
                            except:
                                pass
                    else:
                        self.state = GameState.LEVEL_COMPLETE
                        # 播放通关音效
                        if self.sounds_enabled and self.snd_level_clear:
                            try:
                                self.snd_level_clear.play()
                            except:
                                pass
                else:
                    self.state = GameState.LEVEL_FAILED
                    
    def draw_heart(self, x: int, y: int):
        """绘制桃心图标"""
        # 使用两个圆和一个倒三角组成桃心
        size = 15
        # 左半圆
        pygame.draw.circle(self.screen, COLORS['HEART_PINK'], 
                          (x - size // 3, y - size // 3), size // 2)
        # 右半圆
        pygame.draw.circle(self.screen, COLORS['HEART_PINK'], 
                          (x + size // 3, y - size // 3), size // 2)
        # 下半部分倒三角
        points = [
            (x, y + size // 2),
            (x - size, y - size // 6),
            (x + size, y - size // 6),
        ]
        pygame.draw.polygon(self.screen, COLORS['HEART_PINK'], points)
        
    def draw_grass(self):
        """绘制草地背景"""
        grass_y = SCREEN_HEIGHT - 100
        pygame.draw.rect(self.screen, COLORS['GRASS_GREEN'],
                        (0, grass_y, SCREEN_WIDTH, 100))
        
        # 绘制草叶装饰
        for i in range(0, SCREEN_WIDTH, 30):
            x = i + random.randint(-10, 10)
            if random.random() > 0.7:
                pygame.draw.arc(self.screen, COLORS['GREEN'],
                               (x, grass_y - 20, 15, 30),
                               0, math.pi, 3)
                               
    def draw_title_screen(self):
        # 天空渐变
        draw_vertical_gradient(self.screen, (160, 210, 235), (210, 235, 245))
        
        # 轻微浮动动画
        t = pygame.time.get_ticks() / 1000.0
        float_y = int(math.sin(t * 1.5) * 8)
        
        # 标题（带阴影）
        draw_shadowed_text(self.screen, self.title_font, "气球打字大作战 🎈", COLORS['WHITE'], (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 140 + float_y))
        
        # CTA 按钮样式的提示
        btn_rect = pygame.Rect(0, 0, 280, 64)
        btn_rect.center = (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 30 + float_y)
        hovered = btn_rect.collidepoint(pygame.mouse.get_pos())
        btn_color = (120, 180, 240) if hovered else (100, 170, 235)
        draw_rounded_panel(self.screen, btn_rect, btn_color, border_color=(255, 255, 255), border_width=2, radius=20, shadow=True)
        draw_shadowed_text(self.screen, self.info_font, "按 空格 键开始游戏", COLORS['WHITE'], btn_rect.center)
        
        # 装饰气球（缓慢上浮）
        for i in range(5):
            x = 200 + i * 160
            y = 130 + int((i % 2) * 10 * math.sin(t + i))
            color = BALLOON_COLORS[i % len(BALLOON_COLORS)]
            pygame.draw.ellipse(self.screen, (255, 255, 255), (x - 32, y - 2, 64, 64))
            pygame.draw.ellipse(self.screen, color, (x - 30, y, 60, 60))
            text = self.info_font.render(chr(65 + i), True, COLORS['WHITE'])
            text_rect = text.get_rect(center=(x, y + 30))
            self.screen.blit(text, text_rect)
            
    def draw_game_screen(self):
        # 绘制天空背景（渐变+轻微云层）
        draw_vertical_gradient(self.screen, (160, 210, 235), (210, 235, 245))
        # 简易云朵
        t = pygame.time.get_ticks() / 1000.0
        for i in range(4):
            cx = int((i * 280 + (t * 30) % (SCREEN_WIDTH + 200)) - 100)
            cy = 120 + i % 2 * 40
            cloud_color = (255, 255, 255)
            pygame.draw.ellipse(self.screen, cloud_color, (cx, cy, 140, 50))
            pygame.draw.ellipse(self.screen, cloud_color, (cx + 40, cy - 15, 100, 60))
            pygame.draw.ellipse(self.screen, cloud_color, (cx + 90, cy, 120, 50))
        
        # 绘制草地
        self.draw_grass()
        
        # 绘制顶部信息栏（半透明圆角面板）
        info_y = 12
        panel_rect = pygame.Rect(16, 10, SCREEN_WIDTH - 32, 56)
        panel_surface = pygame.Surface(panel_rect.size, pygame.SRCALPHA)
        draw_rounded_panel(panel_surface, panel_surface.get_rect(), (0, 0, 0, 70), radius=14)
        self.screen.blit(panel_surface, panel_rect.topleft)
        
        # 关卡信息
        draw_shadowed_text(self.screen, self.info_font, f"第{self.current_level}关", COLORS["WHITE"], (36 + 60, info_y + 28))
        
        # 得分
        draw_shadowed_text(self.screen, self.info_font, f"得分: {self.score}", COLORS["WHITE"], (SCREEN_WIDTH - 120, info_y + 28))
        
        # 爱心
        hearts_x = SCREEN_WIDTH // 2 - 60
        for i in range(3):
            if i < self.hearts:
                self.draw_heart(hearts_x + i * 50, info_y + 26)
                
        # 绘制所有气球
        dt = self.clock.get_time() / 1000.0  # 转换为秒
        for balloon in self.balloons:
            balloon.update(dt)
            balloon.draw(self.screen, self.game_font)
            
        # 绘制输入法提示（如果需要）
        self.draw_input_method_hint()
            
    def draw_input_method_hint(self):
        """绘制输入法提示（仅依赖 show_input_hint）"""
        if self.state != GameState.PLAYING:
            return
        if not self.show_input_hint:
            return
        # 底部胶囊样式提示
        text = "🔠 检测到可能是中文输入法，请切到英文（Shift 或 Ctrl+Space）"
        hint_surface = self.info_font.render(text, True, COLORS['WHITE'])
        padding_x, padding_y = 16, 8
        pill_rect = hint_surface.get_rect()
        pill_rect.width += padding_x * 2
        pill_rect.height += padding_y * 2
        pill_rect.center = (SCREEN_WIDTH // 2, SCREEN_HEIGHT - 50)
        draw_rounded_panel(self.screen, pill_rect, (220, 80, 100, 200), radius=18, shadow=True)
        self.screen.blit(hint_surface, hint_surface.get_rect(center=pill_rect.center))
            
    def draw_popup(self, title: str, lines: List[str], button1_text: str, button2_text: str):
        """绘制弹出提示框"""
        # 半透明背景
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 140))
        self.screen.blit(overlay, (0, 0))

        # 弹出框背景（圆角+阴影）
        popup_width = 640
        popup_height = 420
        popup_x = (SCREEN_WIDTH - popup_width) // 2
        popup_y = (SCREEN_HEIGHT - popup_height) // 2
        popup_rect = pygame.Rect(popup_x, popup_y, popup_width, popup_height)
        draw_rounded_panel(self.screen, popup_rect, (255, 255, 255), border_color=(230, 230, 230), border_width=2, radius=18, shadow=True)

        # 标题
        draw_shadowed_text(self.screen, self.game_font, title, (60, 60, 60), (SCREEN_WIDTH // 2, popup_y + 70))

        # 内容行
        y_offset = popup_y + 130
        for line in lines:
            text_surface = self.info_font.render(line, True, (80, 80, 80))
            text_rect = text_surface.get_rect(center=(SCREEN_WIDTH // 2, y_offset))
            self.screen.blit(text_surface, text_rect)
            y_offset += 42

        # 按钮
        button_y = popup_y + popup_height - 90
        button_width = 220
        button_height = 56

        mouse_pos = pygame.mouse.get_pos()
        # 按钮1
        btn1_x = SCREEN_WIDTH // 2 - button_width - 30
        btn1_rect = pygame.Rect(btn1_x, button_y, button_width, button_height)
        hovered1 = btn1_rect.collidepoint(mouse_pos)
        color1 = (120, 180, 240) if hovered1 else (100, 170, 235)
        draw_rounded_panel(self.screen, btn1_rect, color1, border_color=(255, 255, 255), border_width=2, radius=16, shadow=True)
        btn1_text_surface = self.button_font.render(button1_text, True, COLORS['WHITE'])
        self.screen.blit(btn1_text_surface, btn1_text_surface.get_rect(center=btn1_rect.center))

        # 按钮2
        btn2_x = SCREEN_WIDTH // 2 + 30
        btn2_rect = pygame.Rect(btn2_x, button_y, button_width, button_height)
        hovered2 = btn2_rect.collidepoint(mouse_pos)
        color2 = (180, 190, 200) if hovered2 else (165, 175, 185)
        draw_rounded_panel(self.screen, btn2_rect, color2, border_color=(240, 240, 240), border_width=2, radius=16, shadow=True)
        btn2_text_surface = self.button_font.render(button2_text, True, COLORS['WHITE'])
        self.screen.blit(btn2_text_surface, btn2_text_surface.get_rect(center=btn2_rect.center))

        return btn1_rect, btn2_rect
        
    def check_button_click(self, pos, btn1_rect, btn2_rect):
        """检查按钮点击，返回1表示按钮1，2表示按钮2，0表示无点击"""
        if btn1_rect.collidepoint(pos):
            return 1
        elif btn2_rect.collidepoint(pos):
            return 2
        return 0
        
    def draw_level_complete(self):
        self.draw_game_screen()
        lines = [
            f"本关结束！",
            f"总共气球：{self.level_stats['total']}",
            f"击落气球：{self.level_stats['shot']}",
            f"得分：{self.score} 分"
        ]
        if self.current_level < 10:
            btn1, btn2 = self.draw_popup("恭喜过关！", lines, "下一关", "退出游戏")
        else:
            btn1, btn2 = self.draw_popup("恭喜过关！", lines, "重新开始", "退出游戏")
        return btn1, btn2
        
    def draw_level_failed(self):
        self.draw_game_screen()
        lines = [
            f"本关结束！",
            f"总共气球：{self.level_stats['total']}",
            f"击落气球：{self.level_stats['shot']}",
            f"得分：{self.score} 分",
            "很遗憾，未能通关~"
        ]
        btn1, btn2 = self.draw_popup("关卡失败", lines, "重新挑战", "退出游戏")
        return btn1, btn2
        
    def draw_game_over(self):
        self.draw_game_screen()
        lines = [
            "游戏通关 🎉",
            f"总得分：{self.score}",
            f"击落总气球数：{self.total_balloons_shot}",
            "太棒了！你是打字小达人！"
        ]
        btn1, btn2 = self.draw_popup("恭喜通关！", lines, "重新开始", "退出游戏")
        return btn1, btn2
        
    def next_level(self):
        self.current_level += 1
        self.hearts = 3
        self.reset_level()
        self.state = GameState.PLAYING
        
    def restart_game(self):
        self.current_level = 1
        self.score = 0
        self.hearts = 3
        self.total_balloons_shot = 0
        self.total_balloons = 0
        self.reset_level()
        self.state = GameState.PLAYING
        
    def restart_level(self):
        self.hearts = 3
        self.reset_level()
        self.state = GameState.PLAYING
        
    def run(self):
        running = True
        popup_buttons = None
        
        while running:
            dt = self.clock.tick(FPS)
            
            # 事件处理
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                    
                # IME 组合输入事件（中文拼音等）
                elif event.type == pygame.TEXTEDITING:
                    # 收到组合输入事件，视为输入法活跃，显示提示
                    self.last_invalid_input_time = pygame.time.get_ticks()
                    self.show_input_hint = True
                elif event.type == pygame.TEXTINPUT:
                    # 如果 TEXTINPUT 包含非 ASCII，提示；ASCII 则视为有效输入
                    if event.text and not event.text.isascii():
                        self.last_invalid_input_time = pygame.time.get_ticks()
                        self.show_input_hint = True
                    elif event.text and event.text.isascii() and event.text.isalpha():
                        self.last_valid_input_time = pygame.time.get_ticks()
                        self.show_input_hint = False

                elif event.type == pygame.KEYDOWN:
                    if self.state == GameState.TITLE:
                        if event.key == pygame.K_SPACE:
                            self.reset_level()
                            self.state = GameState.PLAYING
                    elif self.state == GameState.PLAYING:
                        current_time = pygame.time.get_ticks()
                        
                        # 输入法提示检测（更稳健的判断）
                        is_letter_key = pygame.K_a <= event.key <= pygame.K_z
                        special_keys = {
                            pygame.K_LSHIFT, pygame.K_RSHIFT, pygame.K_LCTRL, pygame.K_RCTRL,
                            pygame.K_LALT, pygame.K_RALT, pygame.K_TAB, pygame.K_ESCAPE,
                            pygame.K_BACKSPACE, pygame.K_RETURN, pygame.K_SPACE,
                            pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT
                        }
                        is_special = event.key in special_keys
                        
                        # 条件A：unicode 为空且不是特殊键（常见于中文输入法拦截）
                        if event.unicode == '' and not is_special:
                            self.last_invalid_input_time = current_time
                            self.show_input_hint = True
                        # 条件B：unicode 存在但包含非 ASCII（如中文组成字符）
                        elif event.unicode and not event.unicode.isascii():
                            self.last_invalid_input_time = current_time
                            self.show_input_hint = True
                        # 条件C：ASCII 字母，视为有效输入，隐藏提示
                        elif event.unicode and event.unicode.isascii() and event.unicode.isalpha():
                            self.last_valid_input_time = current_time
                            self.show_input_hint = False
                        
                        # 处理键盘输入（多种方式确保兼容性）
                        key_char = None
                        
                        # 方法1：优先使用unicode事件（最可靠）
                        if event.unicode:
                            char = event.unicode.strip()
                            if char and len(char) > 0 and char.isalpha():
                                # 直接使用unicode字符
                                key_char = char
                        
                        # 方法2：使用键码（备用方法）
                        if not key_char:
                            if pygame.K_a <= event.key <= pygame.K_z:
                                # 直接使用键码对应的字母
                                key_char = chr(event.key)
                        
                        # 方法3：尝试获取键盘修饰符来转换大小写
                        if not key_char and event.key >= 97 and event.key <= 122:
                            # ASCII 小写字母范围
                            key_char = chr(event.key)
                        elif not key_char and event.key >= 65 and event.key <= 90:
                            # ASCII 大写字母范围
                            key_char = chr(event.key).lower()
                        
                        # 如果找到了有效的字母，处理输入
                        if key_char:
                            self.handle_key_input(key_char)
                    elif self.state == GameState.LEVEL_COMPLETE:
                        if event.key == pygame.K_RETURN or event.key == pygame.K_SPACE:
                            if self.current_level < 10:
                                self.next_level()
                            else:
                                self.restart_game()
                    elif self.state == GameState.LEVEL_FAILED:
                        if event.key == pygame.K_RETURN or event.key == pygame.K_SPACE:
                            self.restart_level()
                    elif self.state == GameState.GAME_OVER:
                        if event.key == pygame.K_RETURN or event.key == pygame.K_SPACE:
                            self.restart_game()
                            
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    if popup_buttons:
                        btn1, btn2 = popup_buttons
                        clicked = self.check_button_click(event.pos, btn1, btn2)
                        if clicked == 1:
                            if self.state == GameState.LEVEL_COMPLETE:
                                if self.current_level < 10:
                                    self.next_level()
                                else:
                                    self.restart_game()
                            elif self.state == GameState.LEVEL_FAILED:
                                self.restart_level()
                            elif self.state == GameState.GAME_OVER:
                                self.restart_game()
                        elif clicked == 2:
                            running = False
                            
            # 游戏逻辑更新
            if self.state == GameState.PLAYING:
                self.spawn_balloon()
                self.check_balloon_grounded()
                
                # 输入法提示：无效输入出现后显示，2秒后自动隐藏
                now = pygame.time.get_ticks()
                if self.show_input_hint and self.last_invalid_input_time:
                    if now - self.last_invalid_input_time > 2000:
                        self.show_input_hint = False

                # 备用键盘检测方法：使用get_pressed检查按键状态（仅作为事件驱动的补充）
                keys = pygame.key.get_pressed()
                current_key_states = {}
                for i in range(pygame.K_a, pygame.K_z + 1):
                    key_char = chr(i)
                    current_key_states[key_char] = keys[i]
                    
                    # 只在按键刚按下时处理（从释放变为按下）
                    if keys[i] and not self.last_key_states.get(key_char, False):
                        self.handle_key_input(key_char)
                
                self.last_key_states = current_key_states
                
                if self.hearts <= 0:
                    self.state = GameState.LEVEL_FAILED
                else:
                    self.check_level_complete()
                    
            # 绘制
            if self.state == GameState.TITLE:
                self.draw_title_screen()
                popup_buttons = None
            elif self.state == GameState.PLAYING:
                self.draw_game_screen()
                popup_buttons = None
            elif self.state == GameState.LEVEL_COMPLETE:
                popup_buttons = self.draw_level_complete()
            elif self.state == GameState.LEVEL_FAILED:
                popup_buttons = self.draw_level_failed()
            elif self.state == GameState.GAME_OVER:
                popup_buttons = self.draw_game_over()
                
            pygame.display.flip()
            
        pygame.quit()
        sys.exit()

if __name__ == "__main__":
    game = Game()
    game.run()

