import pygame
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
            
        # 绘制气球主体（椭圆）
        pygame.draw.ellipse(screen, self.color, 
                          (self.x - self.radius, self.y - self.radius, 
                           self.radius * 2, self.radius * 2))
        
        # 绘制绳子
        pygame.draw.line(screen, COLORS['BLACK'],
                        (self.x, self.y + self.radius),
                        (self.x, self.string_y),
                        3)
        
        # 绘制字母（先绘制字母，确保清晰可见）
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
        
        # 音效初始化（可选）
        self.sounds_enabled = True
        try:
            pygame.mixer.init()
        except:
            self.sounds_enabled = False
        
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
        # 重置输入法检测（从关卡开始计时）
        self.last_keypress_time = pygame.time.get_ticks()
        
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
            # 播放击中音效（简单实现）
            if self.sounds_enabled:
                try:
                    # 可以在这里添加音效文件
                    pass
                except:
                    pass
                
    def check_balloon_grounded(self):
        ground_y = SCREEN_HEIGHT - 100
        for balloon in self.balloons:
            # 只检查一次，气球落地后立即标记为已处理
            if balloon.active and balloon.is_grounded(ground_y):
                balloon.active = False
                self.hearts -= 1
                # 确保不再处理这个气球
                if self.sounds_enabled:
                    try:
                        # 可以在这里添加音效文件
                        pass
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
                    else:
                        self.state = GameState.LEVEL_COMPLETE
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
        self.screen.fill(COLORS['SKY_BLUE'])
        
        # 标题
        title_text = self.title_font.render("气球打字大作战 🎈", True, COLORS['WHITE'])
        title_rect = title_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 100))
        self.screen.blit(title_text, title_rect)
        
        # 提示
        hint_text = self.info_font.render("按空格键开始游戏", True, COLORS['WHITE'])
        hint_rect = hint_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 50))
        self.screen.blit(hint_text, hint_rect)
        
        # 绘制一些装饰气球
        for i in range(5):
            x = 200 + i * 150
            y = 100
            color = BALLOON_COLORS[i % len(BALLOON_COLORS)]
            pygame.draw.ellipse(self.screen, color,
                              (x - 30, y, 60, 60))
            text = self.info_font.render(chr(65 + i), True, COLORS['WHITE'])
            text_rect = text.get_rect(center=(x, y + 30))
            self.screen.blit(text, text_rect)
            
    def draw_game_screen(self):
        # 绘制天空背景
        self.screen.fill(COLORS['SKY_BLUE'])
        
        # 绘制草地
        self.draw_grass()
        
        # 绘制顶部信息栏
        info_y = 20
        
        # 关卡信息
        level_text = self.info_font.render(f"第{self.current_level}关", True, COLORS['WHITE'])
        self.screen.blit(level_text, (20, info_y))
        
        # 得分
        score_text = self.info_font.render(f"得分: {self.score}", True, COLORS['WHITE'])
        score_rect = score_text.get_rect(topright=(SCREEN_WIDTH - 20, info_y))
        self.screen.blit(score_text, score_rect)
        
        # 爱心
        hearts_x = SCREEN_WIDTH // 2 - 60
        for i in range(3):
            if i < self.hearts:
                self.draw_heart(hearts_x + i * 50, info_y)
                
        # 绘制所有气球
        dt = self.clock.get_time() / 1000.0  # 转换为秒
        for balloon in self.balloons:
            balloon.update(dt)
            balloon.draw(self.screen, self.game_font)
            
        # 绘制输入法提示（如果需要）
        self.draw_input_method_hint()
            
    def draw_input_method_hint(self):
        """绘制输入法提示（轻量检测）"""
        # 只在游戏进行中且超过3秒没有按键时才显示
        if self.state != GameState.PLAYING:
            return
            
        current_time = pygame.time.get_ticks()
        
        # 检查是否超过3秒没有按键
        time_since_last_keypress = current_time - self.last_keypress_time
        if time_since_last_keypress > 3000:  # 3秒
            # 显示提示文字在画面底部中间（红色，放大字号）
            hint_text = self.info_font.render("🔠 检测到可能是中文输入法，请切到英文（Shift 或 Ctrl+Space）", True, COLORS['RED'])
            hint_rect = hint_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT - 50))
            self.screen.blit(hint_text, hint_rect)
            
    def draw_popup(self, title: str, lines: List[str], button1_text: str, button2_text: str):
        """绘制弹出提示框"""
        # 半透明背景
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        overlay.set_alpha(200)
        overlay.fill(COLORS['BLACK'])
        self.screen.blit(overlay, (0, 0))
        
        # 弹出框背景
        popup_width = 600
        popup_height = 400
        popup_x = (SCREEN_WIDTH - popup_width) // 2
        popup_y = (SCREEN_HEIGHT - popup_height) // 2
        
        # 圆角矩形（简化版，用普通矩形）
        pygame.draw.rect(self.screen, COLORS['WHITE'],
                        (popup_x, popup_y, popup_width, popup_height))
        pygame.draw.rect(self.screen, COLORS['BLACK'],
                        (popup_x, popup_y, popup_width, popup_height), 5)
        
        # 标题
        title_surface = self.game_font.render(title, True, COLORS['BLACK'])
        title_rect = title_surface.get_rect(center=(SCREEN_WIDTH // 2, popup_y + 60))
        self.screen.blit(title_surface, title_rect)
        
        # 内容行
        y_offset = popup_y + 120
        for line in lines:
            text_surface = self.info_font.render(line, True, COLORS['BLACK'])
            text_rect = text_surface.get_rect(center=(SCREEN_WIDTH // 2, y_offset))
            self.screen.blit(text_surface, text_rect)
            y_offset += 40
            
        # 按钮
        button_y = popup_y + popup_height - 80
        button_width = 200
        button_height = 50
        
        # 按钮1
        btn1_x = SCREEN_WIDTH // 2 - button_width - 30
        btn1_rect = pygame.Rect(btn1_x, button_y, button_width, button_height)
        pygame.draw.rect(self.screen, COLORS['SKY_BLUE'], btn1_rect)
        pygame.draw.rect(self.screen, COLORS['BLACK'], btn1_rect, 3)
        btn1_text = self.button_font.render(button1_text, True, COLORS['WHITE'])
        btn1_text_rect = btn1_text.get_rect(center=btn1_rect.center)
        self.screen.blit(btn1_text, btn1_text_rect)
        
        # 按钮2
        btn2_x = SCREEN_WIDTH // 2 + 30
        btn2_rect = pygame.Rect(btn2_x, button_y, button_width, button_height)
        pygame.draw.rect(self.screen, COLORS['SKY_BLUE'], btn2_rect)
        pygame.draw.rect(self.screen, COLORS['BLACK'], btn2_rect, 3)
        btn2_text = self.button_font.render(button2_text, True, COLORS['WHITE'])
        btn2_text_rect = btn2_text.get_rect(center=btn2_rect.center)
        self.screen.blit(btn2_text, btn2_text_rect)
        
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
                    
                elif event.type == pygame.KEYDOWN:
                    if self.state == GameState.TITLE:
                        if event.key == pygame.K_SPACE:
                            self.reset_level()
                            self.state = GameState.PLAYING
                    elif self.state == GameState.PLAYING:
                        # 更新最近按键时间（用于输入法检测）
                        self.last_keypress_time = pygame.time.get_ticks()
                        
                        # 处理键盘输入（多种方式确保兼容性）
                        key_char = None
                        
                        # 方法1：优先使用unicode事件（最可靠）
                        if event.unicode:
                            char = event.unicode.strip()
                            if char and len(char) > 0 and char.isalpha():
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

