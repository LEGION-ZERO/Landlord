"""
GUI界面模块 - 完全基于Canvas的重构版本
"""
import tkinter as tk
from tkinter import ttk, messagebox
from typing import List, Optional, Dict, Tuple
from PIL import Image, ImageTk, ImageDraw, ImageFont
import os
from card import Card
from game import Game, Player
from ai import AIPlayer
from logger import logger


class LandlordGameGUI:
    """斗地主游戏GUI - 完全基于Canvas绘制"""
    
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("斗地主")
        self.root.geometry("1400x900")
        self.root.resizable(True, True)
        # 设置最小窗口大小，允许窗口缩小
        self.root.minsize(400, 300)
        
        # 图像资源路径
        self.assets_dir = "assets"
        self.images_dir = os.path.join(self.assets_dir, "images")
        self._ensure_directories()
        
        # 加载图像资源
        self.images = self._load_images()
        
        # 设置背景
        self.root.configure(bg="#87CEEB")
        
        self.game: Optional[Game] = None
        self.ai_player = AIPlayer("normal")
        self.selected_cards: List[Card] = []
        
        # Canvas元素ID存储
        self.canvas_elements: Dict = {}
        
        # 手牌Canvas元素存储（使用Canvas直接绘制，不使用Frame）
        self.hand_card_elements: Dict[Card, int] = {}  # 卡牌对象 -> Canvas元素ID
        self._hand_update_job = None  # 用于防抖的延迟任务ID
        self._updating_hand = False  # 防止并发更新手牌的标志
        self._card_images_cache = []  # 缓存卡牌图片，避免被垃圾回收
        
        self.setup_ui()
    
    def _ensure_directories(self):
        """确保资源目录存在"""
        os.makedirs(self.images_dir, exist_ok=True)
        os.makedirs(os.path.join(self.images_dir, "avatars"), exist_ok=True)
        os.makedirs(os.path.join(self.images_dir, "cards"), exist_ok=True)
    
    def _load_images(self):
        """加载图像资源"""
        images = {}
        
        # 加载背景图（原始图片，不在这里缩放）
        bg_path = os.path.join(self.images_dir, "background.png")
        if os.path.exists(bg_path):
            try:
                img = Image.open(bg_path)
                # 保存原始图片对象，用于后续缩放
                images['background_raw'] = img
            except Exception as e:
                logger.warning(f"无法加载背景图: {e}")
        
        # 加载玩家头像
        avatar_paths = {
            'farmer': os.path.join(self.images_dir, "avatars", "farmer.png"),
            'landlord': os.path.join(self.images_dir, "avatars", "landlord.png"),
        }
        for key, path in avatar_paths.items():
            if os.path.exists(path):
                try:
                    img = Image.open(path)
                    img = img.resize((100, 100), Image.Resampling.LANCZOS)
                    images[key] = ImageTk.PhotoImage(img)
                except Exception as e:
                    logger.warning(f"无法加载头像 {key}: {e}")
        
        # 加载卡牌背面
        card_back_path = os.path.join(self.images_dir, "cards", "card_back.png")
        if os.path.exists(card_back_path):
            try:
                img = Image.open(card_back_path)
                img = img.resize((35, 50), Image.Resampling.LANCZOS)
                images['card_back'] = ImageTk.PhotoImage(img)
            except Exception as e:
                logger.warning(f"无法加载卡牌背面: {e}")
        
        # 加载所有卡牌图片
        cards_dir = os.path.join(self.images_dir, "cards")
        suit_names = {
            'SPADE': 'spade',
            'HEART': 'heart',
            'DIAMOND': 'diamond',
            'CLUB': 'club'
        }
        rank_names = {
            3: '3', 4: '4', 5: '5', 6: '6', 7: '7', 8: '8', 9: '9', 10: '10',
            11: 'J', 12: 'Q', 13: 'K', 14: 'A', 15: '2'
        }
        
        # 加载普通牌（52张）
        from card import Suit, Rank
        for suit_enum, suit_name in suit_names.items():
            for rank_value, rank_name in rank_names.items():
                card_key = f"{suit_name}_{rank_name}"
                card_path = os.path.join(cards_dir, f"{card_key}.png")
                if os.path.exists(card_path):
                    try:
                        img = Image.open(card_path)
                        # 保存原始图片，稍后根据窗口大小缩放
                        images[f'card_{card_key}_raw'] = img
                    except Exception as e:
                        logger.warning(f"无法加载卡牌 {card_key}: {e}")
        
        # 加载王牌
        for joker_name in ['joker_little', 'joker_big']:
            joker_path = os.path.join(cards_dir, f"{joker_name}.png")
            if os.path.exists(joker_path):
                try:
                    img = Image.open(joker_path)
                    images[f'card_{joker_name}_raw'] = img
                except Exception as e:
                    logger.warning(f"无法加载王牌 {joker_name}: {e}")
        
        return images
    
    def setup_ui(self):
        """设置UI界面 - 完全基于Canvas"""
        # 主画布
        self.main_canvas = tk.Canvas(self.root, highlightthickness=0, bg="#87CEEB")
        self.main_canvas.pack(fill=tk.BOTH, expand=True)
        
        # 初始化Canvas元素字典
        self.canvas_elements = {}
        
        # 创建按钮（放在Canvas上）- 先创建按钮
        self._create_buttons()
        
        # 绑定窗口大小变化
        self.main_canvas.bind('<Configure>', self._on_canvas_configure)
        
        # 初始绘制（延迟一下，确保窗口已显示）
        self.root.after(100, self._redraw_all)
    
    def _on_canvas_configure(self, event):
        """画布大小改变时重新绘制"""
        if event.width > 10 and event.height > 10:
            self._redraw_all()
    
    def _redraw_all(self):
        """重新绘制所有元素"""
        # 删除带标签的Canvas元素，包括手牌（直接在Canvas上绘制）
        self.main_canvas.delete("bg", "play_area", "play_text", "landlord", "landlord_text", "player", "status", "hand_card")
        
        # 清空元素字典
        for key in list(self.canvas_elements.keys()):
            if isinstance(self.canvas_elements[key], list):
                self.canvas_elements[key] = []
            else:
                self.canvas_elements[key] = None
        
        width = self.main_canvas.winfo_width()
        height = self.main_canvas.winfo_height()
        
        if width < 10 or height < 10:
            return
        
        # 绘制背景
        self._draw_background(width, height)
        
        # 绘制游戏界面（使用整个窗口宽度）
        self._draw_game_interface(width, height)
        
        # 更新按钮位置
        self._update_widget_positions(width, height)
        
        # 如果游戏正在进行，重新绘制手牌
        if self.game and hasattr(self.game, 'players') and len(self.game.players) > 0:
            human_player = self.game.players[0]
            if human_player.cards:
                # 取消之前的延迟调用（如果存在）
                if hasattr(self, '_hand_update_job') and self._hand_update_job is not None:
                    try:
                        self.root.after_cancel(self._hand_update_job)
                    except:
                        pass
                    self._hand_update_job = None
                # 延迟一下再更新，确保窗口大小已更新
                cards_to_display = human_player.cards
                self._hand_update_job = self.root.after(50, lambda c=cards_to_display: self._safe_update_hand_display(c, preserve_selection=True))
    
    def _update_widget_positions(self, width, height):
        """更新窗口元素（按钮）的位置"""
        # 更新按钮位置
        if hasattr(self, 'button_frame_id'):
            try:
                self.main_canvas.coords(self.button_frame_id, width // 2, height - 50)
            except:
                pass
    
    def _draw_background(self, width, height):
        """绘制背景图"""
        if self.images.get('background_raw'):
            try:
                # 根据窗口大小缩放背景图
                bg_raw = self.images['background_raw']
                # 计算缩放比例，保持宽高比，确保覆盖整个窗口
                scale_w = width / bg_raw.width
                scale_h = height / bg_raw.height
                scale = max(scale_w, scale_h)  # 使用较大的缩放比例，确保完全覆盖
                
                new_width = int(bg_raw.width * scale)
                new_height = int(bg_raw.height * scale)
                
                # 缩放图片
                bg_resized = bg_raw.resize((new_width, new_height), Image.Resampling.LANCZOS)
                bg_img = ImageTk.PhotoImage(bg_resized)
                
                # 保存引用，避免被垃圾回收
                self.images['background'] = bg_img
                
                # 绘制背景图，居中显示
                self.canvas_elements['background'] = self.main_canvas.create_image(
                    width//2, height//2, anchor=tk.CENTER, image=bg_img, tags="bg")
            except Exception as e:
                logger.warning(f"绘制背景图失败: {e}")
                # 纯色背景
                self.main_canvas.create_rectangle(0, 0, width, height, fill="#87CEEB", outline="", tags="bg")
        else:
            # 纯色背景
            self.main_canvas.create_rectangle(0, 0, width, height, fill="#87CEEB", outline="", tags="bg")
    
    def _draw_game_interface(self, width, height):
        """绘制游戏界面元素"""
        # 顶部状态（居中）
        status_y = 30
        self.canvas_elements['status_text'] = self.main_canvas.create_text(
            width // 2, status_y,
            text="准备开始游戏",
            font=("Microsoft YaHei", 20, "bold"),
            fill="#FFFFFF",
            anchor=tk.CENTER,
            tags="status"
        )
        
        # 上家（左上角）- 电脑2
        upper_x = width * 0.12
        upper_y = 100
        self._draw_player_area(upper_x, upper_y, "upper", "电脑2", "农民", 17)
        
        # 下家（右上角）- 电脑1
        lower_x = width * 0.88
        lower_y = 100
        self._draw_player_area(lower_x, lower_y, "lower", "电脑1", "农民", 17)
        
        # 手牌区域（使用Frame叠加在Canvas上，在底部）
        hand_y = height - 180
        # 确保手牌区域不会超出窗口
        if hand_y < 50:
            hand_y = height - 100
        
        # 中间出牌区（玩家自己的出牌区，在手牌上方一点）
        center_x = width * 0.45
        # 出牌区在手牌上方约80-100px，更靠近手牌
        center_y = hand_y - 100
        # 确保出牌区不会太靠上
        if center_y < height * 0.25:
            center_y = height * 0.4
        self._draw_play_area(center_x, center_y, "my")
        
        # 地主信息（右侧中央，人类玩家的头像位置）
        # 位置：垂直居中且稍微在手牌上方一点
        landlord_x = width * 0.75
        # 计算手牌上方一点的位置，同时考虑垂直居中
        # 手牌上方约100-120px，确保在垂直居中附近
        landlord_y = hand_y - 120
        # 如果计算出的位置太靠上，则使用垂直居中
        if landlord_y < height * 0.3:
            landlord_y = height * 0.5
        self._draw_landlord_info(landlord_x, landlord_y)
        
    
    def _draw_player_area(self, x, y, prefix, name, role, card_count):
        """绘制玩家区域"""
        # 头像
        avatar_img = self.images.get('farmer') if role == "农民" else self.images.get('landlord')
        if avatar_img:
            self.canvas_elements[f'{prefix}_avatar'] = self.main_canvas.create_image(
                x, y, image=avatar_img, anchor=tk.CENTER, tags="player")
        else:
            self.canvas_elements[f'{prefix}_avatar'] = self.main_canvas.create_text(
                x, y, text="👤", font=("Arial", 50), anchor=tk.CENTER, tags="player")
        
        # 玩家名称和角色（增加间距，避免与头像重叠）
        name_y = y + 60  # 从50增加到60，给头像更多空间
        # 先绘制黑色阴影（偏移1px），增强可读性
        shadow_id = self.main_canvas.create_text(
            x + 1, name_y + 1,
            text=f"{name}({role}): {card_count}张",
            font=("Microsoft YaHei", 14, "bold"),
            fill="#000000",  # 黑色阴影
            anchor=tk.CENTER,
            tags="player"
        )
        # 再绘制主文字（黄色，统一颜色）
        self.canvas_elements[f'{prefix}_name'] = self.main_canvas.create_text(
            x, name_y,
            text=f"{name}({role}): {card_count}张",
            font=("Microsoft YaHei", 14, "bold"),
            fill="#FFFF00",  # 黄色，统一颜色
            anchor=tk.CENTER,
            tags="player"
        )
        
        # 卡牌背面
        cards_y = name_y + 35  # 从30增加到35
        self._draw_card_backs(x, cards_y, card_count, prefix)
        
        # 出牌区（增加与卡牌的间距，避免重叠）
        # 卡牌显示两行，每行约28px高，加上间距，卡牌区域大约占用70px
        # 出牌区应该在卡牌下方至少30px
        play_y = cards_y + 100  # 从80增加到100，确保不重叠
        self._draw_opponent_play_area(x, play_y, prefix)
    
    def _draw_card_backs(self, x, y, count, prefix):
        """绘制卡牌背面"""
        cards_per_row = 9
        start_x = x - (cards_per_row * 20) // 2
        
        if self.images.get('card_back'):
            card_img = self.images['card_back']
            for i in range(min(count, 18)):
                row = i // cards_per_row
                col = i % cards_per_row
                card_x = start_x + col * 20
                card_y = y + row * 28
                card_id = self.main_canvas.create_image(
                    card_x, card_y, image=card_img, anchor=tk.CENTER, tags="player")
                self.canvas_elements.setdefault(f'{prefix}_cards', []).append(card_id)
        else:
            for i in range(min(count, 18)):
                row = i // cards_per_row
                col = i % cards_per_row
                card_x = start_x + col * 20
                card_y = y + row * 28
                card_id = self.main_canvas.create_text(
                    card_x, card_y, text="🂠", font=("Arial", 18), anchor=tk.CENTER, tags="player")
                self.canvas_elements.setdefault(f'{prefix}_cards', []).append(card_id)
    
    def _draw_opponent_play_area(self, x, y, prefix):
        """绘制对手出牌区（气泡样式）"""
        bg_color = "#FFE4E1" if prefix == "upper" else "#E0F7FA"
        # 绘制气泡形状（圆角矩形）
        # 使用多边形创建更圆润的气泡效果
        points = [
            x - 80, y - 30,
            x + 80, y - 30,
            x + 80, y + 30,
            x - 80, y + 30,
        ]
        area_id = self.main_canvas.create_polygon(
            points,
            fill=bg_color, outline="#CCCCCC", width=2, smooth=True, tags="play_area"
        )
        self.canvas_elements[f'{prefix}_play_area'] = area_id
        
        # 出牌区文字
        self.canvas_elements[f'{prefix}_play_text'] = self.main_canvas.create_text(
            x, y,
            text="等待出牌...",
            font=("Microsoft YaHei", 12),
            fill="#666666",
            anchor=tk.CENTER,
            tags="play_text"
        )
    
    def _draw_play_area(self, x, y, prefix):
        """绘制玩家自己的出牌区（大气泡样式）"""
        # 绘制大气泡（圆角矩形效果）
        points = [
            x - 120, y - 40,
            x + 120, y - 40,
            x + 120, y + 40,
            x - 120, y + 40,
        ]
        area_id = self.main_canvas.create_polygon(
            points,
            fill="#FFFACD", outline="#CCCCCC", width=2, smooth=True, tags="play_area"
        )
        self.canvas_elements[f'{prefix}_play_area'] = area_id
        
        self.canvas_elements[f'{prefix}_play_text'] = self.main_canvas.create_text(
            x, y,
            text="等待出牌...",
            font=("Microsoft YaHei", 16),
            fill="#8B4513",
            anchor=tk.CENTER,
            tags="play_text"
        )
    
    def _draw_landlord_info(self, x, y):
        """绘制地主信息（人类玩家的头像区域）"""
        # 红色方框
        info_id = self.main_canvas.create_rectangle(
            x - 70, y - 60, x + 70, y + 60,
            fill="#DC143C", outline="#8B0000", width=3, tags="landlord"
        )
        self.canvas_elements['landlord_info'] = info_id
        
        # 人类玩家头像（在红色框内中央）
        if self.images.get('landlord'):
            # 使用地主头像图像
            self.canvas_elements['landlord_avatar'] = self.main_canvas.create_image(
                x, y, image=self.images['landlord'], anchor=tk.CENTER, tags="landlord")
        else:
            # 如果没有图像，使用文字
            self.canvas_elements['landlord_avatar'] = self.main_canvas.create_text(
                x, y, text="👑", font=("Arial", 40), anchor=tk.CENTER, tags="landlord")
        
        # 地主文字（在框下方）
        # 先绘制黑色阴影（偏移1px），增强可读性
        shadow_id = self.main_canvas.create_text(
            x + 1, y + 76,  # 移到框外下方，偏移1px
            text="地主: 20张",
            font=("Microsoft YaHei", 13, "bold"),
            fill="#000000",  # 黑色阴影
            anchor=tk.CENTER,
            tags="landlord_text"
        )
        # 再绘制主文字（黄色，与AI玩家统一）
        self.canvas_elements['landlord_text'] = self.main_canvas.create_text(
            x, y + 75,  # 移到框外下方
            text="地主: 20张",
            font=("Microsoft YaHei", 13, "bold"),
            fill="#FFFF00",  # 黄色，与AI玩家统一
            anchor=tk.CENTER,
            tags="landlord_text"
        )
    
    def _create_buttons(self):
        """创建按钮（放在Canvas上）"""
        button_frame = tk.Frame(self.main_canvas, bg="")
        # 初始位置（会在_redraw_all中更新）
        initial_height = 900
        initial_width = 1400
        self.button_frame_id = self.main_canvas.create_window(
            initial_width // 2, initial_height - 50,
            window=button_frame, anchor=tk.CENTER
        )
        
        self.start_button = tk.Button(button_frame, text="开始新游戏",
                                     command=self.start_new_game,
                                     font=("Microsoft YaHei", 10),
                                     bg="#4CAF50", fg="white",
                                     relief=tk.RAISED, bd=2,
                                     padx=15, pady=8, cursor="hand2")
        self.start_button.pack(side=tk.LEFT, padx=5)
        
        self.landlord_button = tk.Button(button_frame, text="抢地主",
                                        command=self.become_landlord,
                                        state=tk.DISABLED,
                                        font=("Microsoft YaHei", 11, "bold"),
                                        bg="#FF6B6B", fg="white",
                                        relief=tk.RAISED, bd=2,
                                        padx=20, pady=8, cursor="hand2")
        self.landlord_button.pack(side=tk.LEFT, padx=5)
        self.landlord_button.pack_forget()
        
        self.pass_landlord_button = tk.Button(button_frame, text="不抢",
                                             command=self.pass_landlord,
                                             state=tk.DISABLED,
                                             font=("Microsoft YaHei", 10),
                                             bg="#95A5A6", fg="white",
                                             relief=tk.RAISED, bd=2,
                                             padx=15, pady=8, cursor="hand2")
        self.pass_landlord_button.pack(side=tk.LEFT, padx=5)
        self.pass_landlord_button.pack_forget()
        
        self.play_button = tk.Button(button_frame, text="出牌",
                                     command=self.play_selected_cards,
                                     state=tk.DISABLED,
                                     font=("Microsoft YaHei", 11, "bold"),
                                     bg="#3498DB", fg="white",
                                     relief=tk.RAISED, bd=2,
                                     padx=25, pady=8, cursor="hand2")
        self.play_button.pack(side=tk.LEFT, padx=5)
        self.play_button.pack_forget()  # 初始隐藏
        
        self.pass_button = tk.Button(button_frame, text="过",
                                    command=self.pass_turn,
                                    state=tk.DISABLED,
                                    font=("Microsoft YaHei", 10),
                                    bg="#95A5A6", fg="white",
                                    relief=tk.RAISED, bd=2,
                                    padx=20, pady=8, cursor="hand2")
        self.pass_button.pack(side=tk.LEFT, padx=5)
        self.pass_button.pack_forget()  # 初始隐藏
    
    def start_new_game(self):
        """开始新游戏"""
        logger.info("=" * 50)
        logger.info("开始新游戏")
        self.game = Game()
        
        human_player = Player("你", is_human=True)
        ai_player1 = Player("电脑1", is_human=False)
        ai_player2 = Player("电脑2", is_human=False)
        
        self.game.add_player(human_player)
        self.game.add_player(ai_player1)
        self.game.add_player(ai_player2)
        logger.info("玩家创建完成")
        
        self.game.deal_cards()
        self.update_ui()
        
        if 'status_text' in self.canvas_elements and self.canvas_elements['status_text']:
            self.main_canvas.itemconfig(self.canvas_elements['status_text'], text="开始抢地主！")
        # 隐藏开始新游戏按钮（使用多种方法确保完全隐藏）
        self.start_button.pack_forget()
        self.start_button.lower()  # 移到最底层
        # 显示抢地主相关按钮
        self.landlord_button.pack(side=tk.LEFT, padx=5)
        self.pass_landlord_button.pack(side=tk.LEFT, padx=5)
        self.landlord_button.config(state=tk.NORMAL)
        self.pass_landlord_button.config(state=tk.NORMAL)
        # 确保出牌和过牌按钮隐藏
        self.play_button.pack_forget()
        self.pass_button.pack_forget()
        # 更新Frame布局
        self.root.update_idletasks()
        logger.info("进入抢地主阶段")
    
    def become_landlord(self):
        """成为地主"""
        if self.game is None:
            return
        
        try:
            self.game.set_landlord(0)
            # 隐藏抢地主相关按钮
            self.landlord_button.pack_forget()
            self.landlord_button.lower()
            self.pass_landlord_button.pack_forget()
            self.pass_landlord_button.lower()
            # 确保开始新游戏按钮隐藏
            self.start_button.pack_forget()
            self.start_button.lower()
            
            # 延迟更新UI，避免阻塞
            self.root.after(10, lambda: self._safe_update_ui_after_landlord())
            
            if 'status_text' in self.canvas_elements and self.canvas_elements['status_text']:
                self.main_canvas.itemconfig(self.canvas_elements['status_text'], text="你是地主！游戏开始")
            
            # 显示出牌和过牌按钮
            self.play_button.pack(side=tk.LEFT, padx=5)
            self.pass_button.pack(side=tk.LEFT, padx=5)
            
            # 更新Frame布局
            self.root.update_idletasks()
            
            if self.game.current_player_index == 0:
                self.play_button.config(state=tk.NORMAL)
                self.pass_button.config(state=tk.DISABLED)
            else:
                self.ai_turn()
        except Exception as e:
            logger.error(f"成为地主时出错: {e}")
            import traceback
            traceback.print_exc()
    
    def _safe_update_ui_after_landlord(self):
        """安全更新UI（用于延迟调用）"""
        try:
            if self.game:
                self.update_ui()
        except Exception as e:
            logger.error(f"更新UI时出错: {e}")
            import traceback
            traceback.print_exc()
    
    def pass_landlord(self):
        """不抢地主"""
        if self.game is None:
            return
        
        ai_players = [p for p in self.game.players if not p.is_human]
        landlord_set = False
        
        for i, player in enumerate(ai_players):
            if self.ai_player.decide_landlord(player):
                self.game.set_landlord(i + 1)
                landlord_set = True
                if 'status_text' in self.canvas_elements and self.canvas_elements['status_text']:
                    self.main_canvas.itemconfig(self.canvas_elements['status_text'], 
                                              text=f"{player.name}成为地主！")
                break
        
        if not landlord_set:
            import random
            landlord_index = random.randint(1, 2)
            self.game.set_landlord(landlord_index)
            if 'status_text' in self.canvas_elements and self.canvas_elements['status_text']:
                self.main_canvas.itemconfig(self.canvas_elements['status_text'],
                                          text=f"{self.game.players[landlord_index].name}成为地主！")
        
        # 隐藏抢地主相关按钮
        self.landlord_button.pack_forget()
        self.landlord_button.lower()
        self.pass_landlord_button.pack_forget()
        self.pass_landlord_button.lower()
        # 确保开始新游戏按钮隐藏
        self.start_button.pack_forget()
        self.start_button.lower()
        self.update_ui()
        
        # 显示出牌和过牌按钮
        self.play_button.pack(side=tk.LEFT, padx=5)
        self.pass_button.pack(side=tk.LEFT, padx=5)
        
        # 更新Frame布局
        self.root.update_idletasks()
        
        if self.game.current_player_index == 0:
            self.play_button.config(state=tk.NORMAL)
            self.pass_button.config(state=tk.DISABLED)
        else:
            self.ai_turn()
    
    def update_ui(self):
        """更新UI显示"""
        if self.game is None:
            return
        
        players = self.game.players
        human_player = players[0]
        upper_player = players[2]
        lower_player = players[1]
        
        role_human = "地主" if human_player.is_landlord else "农民"
        role_upper = "地主" if upper_player.is_landlord else "农民"
        role_lower = "地主" if lower_player.is_landlord else "农民"
        
        # 更新文字
        if 'upper_name' in self.canvas_elements and self.canvas_elements['upper_name']:
            self.main_canvas.itemconfig(self.canvas_elements['upper_name'],
                                       text=f"{upper_player.name}({role_upper}): {upper_player.card_count()}张")
        if 'lower_name' in self.canvas_elements and self.canvas_elements['lower_name']:
            self.main_canvas.itemconfig(self.canvas_elements['lower_name'],
                                       text=f"{lower_player.name}({role_lower}): {lower_player.card_count()}张")
        
        # 更新卡牌背面
        self._update_card_backs("upper", upper_player.card_count())
        self._update_card_backs("lower", lower_player.card_count())
        
        # 更新头像
        self._update_avatar("upper", role_upper)
        self._update_avatar("lower", role_lower)
        
        # 更新地主信息和头像
        width = self.main_canvas.winfo_width()
        height = self.main_canvas.winfo_height()
        landlord_x = width * 0.75
        # 计算手牌位置，然后计算地主信息位置（手牌上方一点）
        hand_y = height - 180
        if hand_y < 50:
            hand_y = height - 100
        landlord_y = hand_y - 120
        # 如果计算出的位置太靠上，则使用垂直居中
        if landlord_y < height * 0.3:
            landlord_y = height * 0.5
        
        if human_player.is_landlord:
            if 'landlord_text' in self.canvas_elements and self.canvas_elements['landlord_text']:
                self.main_canvas.itemconfig(self.canvas_elements['landlord_text'],
                                           text=f"地主: {human_player.card_count()}张")
            # 更新地主头像
            if 'landlord_avatar' in self.canvas_elements and self.canvas_elements['landlord_avatar']:
                self.main_canvas.delete(self.canvas_elements['landlord_avatar'])
            if self.images.get('landlord'):
                self.canvas_elements['landlord_avatar'] = self.main_canvas.create_image(
                    landlord_x, landlord_y, image=self.images['landlord'], anchor=tk.CENTER, tags="landlord")
            else:
                self.canvas_elements['landlord_avatar'] = self.main_canvas.create_text(
                    landlord_x, landlord_y, text="👑", font=("Arial", 40), anchor=tk.CENTER, tags="landlord")
        else:
            for player in players:
                if player.is_landlord:
                    if 'landlord_text' in self.canvas_elements and self.canvas_elements['landlord_text']:
                        self.main_canvas.itemconfig(self.canvas_elements['landlord_text'],
                                                   text=f"{player.name}(地主): {player.card_count()}张")
                    # 更新地主头像
                    if 'landlord_avatar' in self.canvas_elements and self.canvas_elements['landlord_avatar']:
                        self.main_canvas.delete(self.canvas_elements['landlord_avatar'])
                    if self.images.get('landlord'):
                        self.canvas_elements['landlord_avatar'] = self.main_canvas.create_image(
                            landlord_x, landlord_y, image=self.images['landlord'], anchor=tk.CENTER, tags="landlord")
                    else:
                        self.canvas_elements['landlord_avatar'] = self.main_canvas.create_text(
                            landlord_x, landlord_y, text="👑", font=("Arial", 40), anchor=tk.CENTER, tags="landlord")
                    break
        
        # 更新手牌
        self.update_hand_display(human_player.cards)
        
        # 更新出牌区
        self._update_play_area(0, "my")
        self._update_play_area(1, "lower")
        self._update_play_area(2, "upper")
    
    def _update_card_backs(self, prefix, count):
        """更新卡牌背面"""
        # 删除旧的
        for card_id in self.canvas_elements.get(f'{prefix}_cards', []):
            try:
                self.main_canvas.delete(card_id)
            except:
                pass
        self.canvas_elements[f'{prefix}_cards'] = []
        
        # 获取位置（使用新的布局）
        width = self.main_canvas.winfo_width()
        if prefix == "upper":
            x = width * 0.12
            y = 100 + 60 + 35  # avatar_y + name_y_offset + cards_y_offset (调整间距)
        else:
            x = width * 0.88
            y = 100 + 60 + 35
        
        self._draw_card_backs(x, y, count, prefix)
    
    def _update_avatar(self, prefix, role):
        """更新头像"""
        avatar_img = self.images.get('farmer') if role == "农民" else self.images.get('landlord')
        width = self.main_canvas.winfo_width()
        if prefix == "upper":
            x = width * 0.12
            y = 100
        else:
            x = width * 0.88
            y = 100
        
        # 删除旧头像
        if f'{prefix}_avatar' in self.canvas_elements and self.canvas_elements[f'{prefix}_avatar']:
            try:
                self.main_canvas.delete(self.canvas_elements[f'{prefix}_avatar'])
            except:
                pass
        
        # 创建新头像
        if avatar_img:
            self.canvas_elements[f'{prefix}_avatar'] = self.main_canvas.create_image(
                x, y, image=avatar_img, anchor=tk.CENTER, tags="player")
        else:
            self.canvas_elements[f'{prefix}_avatar'] = self.main_canvas.create_text(
                x, y, text="👤", font=("Arial", 50), anchor=tk.CENTER, tags="player")
    
    def _update_play_area(self, player_index, prefix):
        """更新出牌区"""
        player = self.game.players[player_index]
        current_round_data = []
        for play_player_index, card_type_name, cards in self.game.current_round_plays:
            if play_player_index == player_index:
                current_round_data.append((card_type_name, cards))
        
        if current_round_data:
            card_type_name, cards = current_round_data[-1]
            cards_str = "  ".join(str(c) for c in cards)
            text = f"{card_type_name}: {cards_str}"
        elif player_index in self.game.last_pass_players:
            text = "过牌"
        else:
            text = "等待出牌..."
        
        if f'{prefix}_play_text' in self.canvas_elements and self.canvas_elements[f'{prefix}_play_text']:
            try:
                self.main_canvas.itemconfig(self.canvas_elements[f'{prefix}_play_text'], text=text)
            except:
                pass
    
    def _safe_update_hand_display(self, cards: List[Card], preserve_selection: bool = False):
        """安全更新手牌显示（用于延迟调用）"""
        # 重置任务ID
        self._hand_update_job = None
        # 调用实际更新方法
        self.update_hand_display(cards, preserve_selection)
    
    def update_hand_display(self, cards: List[Card], preserve_selection: bool = False):
        """更新手牌显示 - 直接在Canvas上绘制"""
        # 防止并发调用
        if self._updating_hand:
            return
        
        # 设置更新标志
        self._updating_hand = True
        
        try:
            if preserve_selection:
                # 使用对象ID来精确匹配选中的牌，避免相同点数的牌被误匹配
                old_selected_ids = {id(c) for c in self.selected_cards}
            else:
                old_selected_ids = set()
                self.selected_cards = []
            
            # 删除所有手牌Canvas元素
            self.main_canvas.delete("hand_card")
            self.main_canvas.delete("hand_card_hover")  # 删除悬停边框
            self.hand_card_elements.clear()
            # 清空图片缓存（避免内存泄漏）
            self._card_images_cache.clear()
            
            if not cards:
                return
            
            # 获取Canvas尺寸
            width = self.main_canvas.winfo_width()
            height = self.main_canvas.winfo_height()
            
            if width < 10 or height < 10:
                return
            
            # 计算手牌区域位置
            hand_y = height - 180
            if hand_y < 50:
                hand_y = height - 100
            
            # 计算布局参数
            padx = 5
            pady = 5
            card_width = 60
            card_spacing = 3
            # 卡牌图片比例是 2:3 (200x300)，根据宽度计算高度
            card_height = int(card_width * 1.5)
            
            # 计算每行能放多少张牌
            available_width = width - 200  # 左右各留100px边距
            cards_per_row = max(1, int((available_width - padx * 2) / (card_width + card_spacing)))
            
            # 计算需要多少行
            total_rows = (len(cards) + cards_per_row - 1) // cards_per_row if cards_per_row > 0 else 1
            
            # 调整卡牌尺寸以适应窗口
            if cards_per_row > 0:
                available_width_per_card = (available_width - padx * 2) / cards_per_row - card_spacing
                card_width = max(50, min(80, int(available_width_per_card)))
                # 根据新的宽度重新计算高度，保持2:3比例
                card_height = int(card_width * 1.5)
            
            # 计算起始X位置（居中）
            total_width = cards_per_row * (card_width + card_spacing) - card_spacing
            start_x = (width - total_width) // 2
            
            # 绘制每张牌
            row = 0
            col = 0
            for i, card in enumerate(cards):
                # 使用对象ID来精确匹配，避免相同点数的牌被误匹配
                is_selected = id(card) in old_selected_ids
                
                # 计算位置
                x = start_x + col * (card_width + card_spacing) + card_width // 2
                y = hand_y - row * (card_height + pady) - card_height // 2
                
                # 如果选中，向上移动一点
                if is_selected:
                    y -= 10
                
                # 计算卡牌位置
                x1 = x - card_width // 2
                y1 = y - card_height // 2
                x2 = x + card_width // 2
                y2 = y + card_height // 2
                
                # 获取卡牌图片
                card_img_key = self._get_card_image_key(card)
                card_img_raw = self.images.get(card_img_key)
                
                if card_img_raw:
                    try:
                        # 根据窗口大小缩放图片
                        img_width = max(1, card_width)  # 确保宽度至少为1
                        img_height = max(1, card_height)  # 确保高度至少为1
                        card_img_resized = card_img_raw.resize((img_width, img_height), Image.Resampling.LANCZOS)
                        card_img = ImageTk.PhotoImage(card_img_resized)
                        
                        # 保存引用，避免被垃圾回收
                        self._card_images_cache.append(card_img)
                        
                        # 绘制卡牌图片
                        img_id = self.main_canvas.create_image(
                            x, y,
                            image=card_img,
                            anchor=tk.CENTER,
                            tags="hand_card"
                        )
                        
                        # 如果选中，添加高亮边框
                        if is_selected:
                            border_id = self.main_canvas.create_rectangle(
                                x1 - 3, y1 - 3, x2 + 3, y2 + 3,
                                outline="#90EE90",
                                width=3,
                                tags="hand_card"
                            )
                        
                        # 存储卡牌元素ID
                        self.hand_card_elements[card] = img_id
                        
                        # 绑定点击事件
                        self.main_canvas.tag_bind(img_id, "<Button-1>", lambda e, c=card: self.toggle_card_selection(c))
                        
                        # 添加鼠标悬停效果
                        def on_enter(e, img_id=img_id, x1=x1, y1=y1, x2=x2, y2=y2):
                            if img_id in self.hand_card_elements.values():
                                # 添加悬停边框
                                hover_border = self.main_canvas.create_rectangle(
                                    x1 - 2, y1 - 2, x2 + 2, y2 + 2,
                                    outline="#FFD700",
                                    width=2,
                                    tags="hand_card_hover"
                                )
                        
                        def on_leave(e):
                            # 删除悬停边框
                            self.main_canvas.delete("hand_card_hover")
                        
                        self.main_canvas.tag_bind(img_id, "<Enter>", on_enter)
                        self.main_canvas.tag_bind(img_id, "<Leave>", on_leave)
                    except Exception as e:
                        logger.warning(f"加载卡牌图片失败 {card_img_key}: {e}")
                        # 如果图片加载失败，回退到文字显示
                        card_img_raw = None
                else:
                    # 如果没有图片，回退到文字显示
                    card_color = self._get_card_color(card)
                    border_color = "#90EE90" if is_selected else "#CCCCCC"
                    border_width = 3 if is_selected else 1
                    
                    # 创建卡牌背景矩形
                    rect_id = self.main_canvas.create_rectangle(
                        x1, y1, x2, y2,
                        fill=card_color,
                        outline=border_color,
                        width=border_width,
                        tags="hand_card"
                    )
                    
                    # 创建卡牌文字
                    card_text = f"[{str(card)}]" if is_selected else str(card)
                    text_color = "#000000" if is_selected else self._get_text_color(card)
                    text_id = self.main_canvas.create_text(
                        x, y,
                        text=card_text,
                        font=("Microsoft YaHei", 10, "bold" if is_selected else "normal"),
                        fill=text_color,
                        tags="hand_card"
                    )
                    
                    # 存储卡牌元素ID
                    self.hand_card_elements[card] = rect_id
                    
                    # 绑定点击事件
                    self.main_canvas.tag_bind(rect_id, "<Button-1>", lambda e, c=card: self.toggle_card_selection(c))
                    self.main_canvas.tag_bind(text_id, "<Button-1>", lambda e, c=card: self.toggle_card_selection(c))
                    
                    # 添加鼠标悬停效果
                    def on_enter(e, r_id=rect_id):
                        if r_id in self.hand_card_elements.values():
                            self.main_canvas.itemconfig(r_id, outline="#FFD700", width=2)
                    
                    def on_leave(e, r_id=rect_id):
                        card_obj = None
                        for c, elem_id in self.hand_card_elements.items():
                            if elem_id == r_id:
                                card_obj = c
                                break
                        if card_obj:
                            is_sel = id(card_obj) in {id(c) for c in self.selected_cards}
                            self.main_canvas.itemconfig(r_id, outline="#90EE90" if is_sel else "#CCCCCC", width=3 if is_sel else 1)
                    
                    self.main_canvas.tag_bind(rect_id, "<Enter>", on_enter)
                    self.main_canvas.tag_bind(rect_id, "<Leave>", on_leave)
                    self.main_canvas.tag_bind(text_id, "<Enter>", on_enter)
                    self.main_canvas.tag_bind(text_id, "<Leave>", on_leave)
                
                col += 1
                if col >= cards_per_row:
                    col = 0
                    row += 1
        finally:
            # 重置更新标志
            self._updating_hand = False
    
    def toggle_card_selection(self, card: Card):
        """切换牌的选中状态"""
        # 使用对象ID来精确匹配，避免相同点数的牌被误匹配
        card_id = id(card)
        selected_ids = [id(c) for c in self.selected_cards]
        
        if card_id in selected_ids:
            # 找到并移除相同的对象
            self.selected_cards = [c for c in self.selected_cards if id(c) != card_id]
        else:
            self.selected_cards.append(card)
        
        if self.game:
            self.update_hand_display(self.game.players[0].cards, preserve_selection=True)
    
    def _get_card_image_key(self, card: Card) -> str:
        """获取卡牌对应的图片键名"""
        from card import Suit, Rank
        
        if card.suit == Suit.JOKER:
            if card.rank == Rank.LITTLE_JOKER:
                return 'card_joker_little_raw'
            else:
                return 'card_joker_big_raw'
        
        suit_names = {
            Suit.SPADE: 'spade',
            Suit.HEART: 'heart',
            Suit.DIAMOND: 'diamond',
            Suit.CLUB: 'club'
        }
        rank_names = {
            Rank.THREE: '3', Rank.FOUR: '4', Rank.FIVE: '5', Rank.SIX: '6',
            Rank.SEVEN: '7', Rank.EIGHT: '8', Rank.NINE: '9', Rank.TEN: '10',
            Rank.JACK: 'J', Rank.QUEEN: 'Q', Rank.KING: 'K', Rank.ACE: 'A', Rank.TWO: '2'
        }
        
        suit_name = suit_names[card.suit]
        rank_name = rank_names[card.rank]
        return f'card_{suit_name}_{rank_name}_raw'
    
    def _get_card_color(self, card: Card) -> str:
        """根据花色获取卡牌背景颜色（备用，如果图片加载失败时使用）"""
        from card import Suit
        if card.suit == Suit.SPADE:
            return "#E8E8E8"
        elif card.suit == Suit.HEART:
            return "#FFE4E1"
        elif card.suit == Suit.DIAMOND:
            return "#FFE4E1"
        elif card.suit == Suit.CLUB:
            return "#E8E8E8"
        else:
            return "#FFFACD"
    
    def _get_text_color(self, card: Card) -> str:
        """根据花色获取文字颜色"""
        from card import Suit
        if card.suit == Suit.HEART or card.suit == Suit.DIAMOND:
            return "#DC143C"
        elif card.suit == Suit.JOKER:
            return "#8B0000"
        else:
            return "#000000"
    
    def play_selected_cards(self):
        """出牌"""
        if self.game is None:
            return
        
        if self.game.current_player_index != 0:
            messagebox.showwarning("提示", "还没轮到您出牌")
            return
        
        success, message = self.game.play_cards(self.selected_cards)
        
        if success:
            self.selected_cards = []
            self.update_ui()
            
            if self.game.game_over:
                messagebox.showinfo("游戏结束", message)
                self.start_button.pack(side=tk.LEFT, padx=5)
                self.play_button.config(state=tk.DISABLED)
                self.pass_button.config(state=tk.DISABLED)
            else:
                self.play_button.config(state=tk.DISABLED)
                self.pass_button.config(state=tk.DISABLED)
                self.ai_turn()
        else:
            messagebox.showerror("错误", message)
    
    def pass_turn(self):
        """过牌"""
        if self.game is None:
            return
        
        if self.game.current_player_index != 0:
            messagebox.showwarning("提示", "还没轮到您出牌")
            return
        
        if self.game.pass_turn():
            self.selected_cards = []
            if self.game:
                self.update_hand_display(self.game.players[0].cards)
            self.update_ui()
            self.play_button.config(state=tk.DISABLED)
            self.pass_button.config(state=tk.DISABLED)
            self.ai_turn()
        else:
            messagebox.showwarning("提示", "您必须出牌")
    
    def ai_turn(self):
        """AI回合"""
        if self.game is None or self.game.game_over:
            return
        
        self.root.after(1000, self._execute_ai_turn)
    
    def _execute_ai_turn(self):
        """执行AI出牌"""
        if self.game is None or self.game.game_over:
            return
        
        current_player = self.game.get_current_player()
        
        if current_player.is_human:
            self.play_button.config(state=tk.NORMAL)
            if self.game.last_player_index != self.game.current_player_index:
                self.pass_button.config(state=tk.NORMAL)
            if 'status_text' in self.canvas_elements and self.canvas_elements['status_text']:
                self.main_canvas.itemconfig(self.canvas_elements['status_text'], text="轮到您出牌")
            return
        
        cards = self.ai_player.choose_cards(self.game, current_player)
        
        if cards:
            success, message = self.game.play_cards(cards)
            if success:
                self.update_ui()
                if self.game.game_over:
                    messagebox.showinfo("游戏结束", message)
                    self.start_button.pack(side=tk.LEFT, padx=5)
                    self.play_button.config(state=tk.DISABLED)
                    self.pass_button.config(state=tk.DISABLED)
                else:
                    self.root.after(1000, self.ai_turn)
        else:
            if self.game.pass_turn():
                self.update_ui()
                if not self.game.game_over:
                    self.root.after(1000, self.ai_turn)


def main():
    """主函数"""
    root = tk.Tk()
    app = LandlordGameGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
