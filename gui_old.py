"""
GUI界面模块
"""
import tkinter as tk
from tkinter import ttk, messagebox
from typing import List, Optional
from PIL import Image, ImageTk
import os
from card import Card
from game import Game, Player
from ai import AIPlayer
from logger import logger


class LandlordGameGUI:
    """斗地主游戏GUI"""
    
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("斗地主")
        self.root.geometry("1400x900")
        self.root.resizable(True, True)
        
        # 图像资源路径
        self.assets_dir = "assets"
        self.images_dir = os.path.join(self.assets_dir, "images")
        self._ensure_directories()
        
        # 加载图像资源
        self.images = self._load_images()
        
        # 设置背景
        if self.images.get('background'):
            self.root.configure(bg="#87CEEB")  # 天空蓝作为默认背景
        else:
            self.root.configure(bg="#87CEEB")
        
        self.game: Optional[Game] = None
        self.ai_player = AIPlayer("normal")
        self.selected_cards: List[Card] = []
        
        self.setup_ui()
    
    def _ensure_directories(self):
        """确保资源目录存在"""
        os.makedirs(self.images_dir, exist_ok=True)
        # 创建子目录
        os.makedirs(os.path.join(self.images_dir, "avatars"), exist_ok=True)
        os.makedirs(os.path.join(self.images_dir, "cards"), exist_ok=True)
    
    def _load_images(self):
        """加载图像资源"""
        images = {}
        
        # 加载背景图
        bg_path = os.path.join(self.images_dir, "background.png")
        if os.path.exists(bg_path):
            try:
                img = Image.open(bg_path)
                images['background'] = ImageTk.PhotoImage(img)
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
                    img = img.resize((80, 80), Image.Resampling.LANCZOS)
                    images[key] = ImageTk.PhotoImage(img)
                except Exception as e:
                    logger.warning(f"无法加载头像 {key}: {e}")
        
        # 加载卡牌背面
        card_back_path = os.path.join(self.images_dir, "cards", "card_back.png")
        if os.path.exists(card_back_path):
            try:
                img = Image.open(card_back_path)
                img = img.resize((30, 42), Image.Resampling.LANCZOS)
                images['card_back'] = ImageTk.PhotoImage(img)
            except Exception as e:
                logger.warning(f"无法加载卡牌背面: {e}")
        
        return images
    
    def _draw_background_on_canvas(self, canvas):
        """在指定画布上绘制背景"""
        def update_background(event=None):
            if self.images.get('background'):
                canvas.delete("bg")
                width = canvas.winfo_width()
                height = canvas.winfo_height()
                if width > 1 and height > 1:
                    # 缩放背景图以适应画布
                    bg_img = self.images['background']
                    canvas.create_image(width//2, height//2, anchor=tk.CENTER, 
                                     image=bg_img, tags="bg")
        
        canvas.bind('<Configure>', update_background)
        canvas.update_idletasks()
        update_background()
    
    def _create_game_area(self):
        """创建游戏区域（占位方法，实际布局在setup_ui中完成）"""
        pass
    
    def setup_ui(self):
        """设置UI界面 - 完全基于Canvas绘制"""
        # 主画布 - 作为整个窗口的背景和游戏界面
        self.main_canvas = tk.Canvas(self.root, highlightthickness=0, bg="#87CEEB")
        self.main_canvas.pack(fill=tk.BOTH, expand=True)
        
        # 存储Canvas元素ID
        self.canvas_elements = {
            'background': None,
            'status_text': None,
            'player_info': None,
            'upper_avatar': None,
            'upper_name': None,
            'upper_cards': [],
            'upper_play_area': None,
            'lower_avatar': None,
            'lower_name': None,
            'lower_cards': [],
            'lower_play_area': None,
            'my_play_area': None,
            'landlord_info': None,
            'hand_cards': [],
            'buttons': {}
        }
        
        # 绑定窗口大小变化
        self.main_canvas.bind('<Configure>', self._on_canvas_configure)
        
        # 初始绘制
        self._redraw_all()
        
        # 顶部状态栏
        status_frame = tk.Frame(main_frame, bg="#E8E8E8", relief=tk.RAISED, bd=2)
        status_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.status_label = tk.Label(status_frame, text="准备开始游戏", 
                                     font=("Microsoft YaHei", 14, "bold"), 
                                     bg="#E8E8E8", fg="#333333")
        self.status_label.pack(side=tk.LEFT, padx=15, pady=8)
        
        self.player_info_label = tk.Label(status_frame, text="", 
                                          font=("Microsoft YaHei", 11), 
                                          bg="#E8E8E8", fg="#666666")
        self.player_info_label.pack(side=tk.RIGHT, padx=15, pady=8)
        
        # 上方：对手区域（上家和下家）
        top_frame = tk.Frame(main_frame, bg="#F5F5F5")
        top_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        # 上家（左侧）- 电脑2（索引2）
        upper_frame = tk.Frame(top_frame, bg="#F5F5F5")
        upper_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(10, 5))
        
        # 玩家头像（如果有图像）
        self.upper_avatar_label = tk.Label(upper_frame, bg="#F5F5F5")
        if self.images.get('farmer'):
            self.upper_avatar_label.config(image=self.images['farmer'])
        else:
            self.upper_avatar_label.config(text="👤", font=("Arial", 40))
        self.upper_avatar_label.pack(pady=5)
        
        self.upper_player_label = tk.Label(upper_frame, text="电脑2(农民): 17张", 
                                           font=("Microsoft YaHei", 12, "bold"),
                                           bg="#F5F5F5", fg="#333333", pady=5)
        self.upper_player_label.pack()
        
        # 显示卡牌背面（代表手牌数量）
        self.upper_cards_frame = tk.Frame(upper_frame, bg="#F5F5F5")
        self.upper_cards_frame.pack(pady=5)
        
        # 出牌区
        self.upper_play_area = tk.Frame(upper_frame, bg="#FFE4E1", 
                                       relief=tk.RAISED, bd=2)
        self.upper_play_area.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        play_title1 = tk.Label(self.upper_play_area, text="出牌区", 
                               font=("Microsoft YaHei", 9),
                               bg="#FFE4E1", fg="#333333")
        play_title1.pack(pady=(5, 0))
        
        self.upper_play_label = tk.Label(self.upper_play_area, text="等待出牌...", 
                                        font=("Microsoft YaHei", 11),
                                        bg="#FFE4E1", fg="#666666",
                                        wraplength=250, justify=tk.CENTER)
        self.upper_play_label.pack(padx=5, pady=5, expand=True)
        
        # 下家（右侧）- 电脑1（索引1）
        lower_frame = tk.Frame(top_frame, bg="#F5F5F5")
        lower_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(5, 10))
        
        # 玩家头像（如果有图像）
        self.lower_avatar_label = tk.Label(lower_frame, bg="#F5F5F5")
        if self.images.get('farmer'):
            self.lower_avatar_label.config(image=self.images['farmer'])
        else:
            self.lower_avatar_label.config(text="👤", font=("Arial", 40))
        self.lower_avatar_label.pack(pady=5)
        
        self.lower_player_label = tk.Label(lower_frame, text="电脑1(农民): 17张", 
                                           font=("Microsoft YaHei", 12, "bold"),
                                           bg="#F5F5F5", fg="#333333", pady=5)
        self.lower_player_label.pack()
        
        # 显示卡牌背面（代表手牌数量）
        self.lower_cards_frame = tk.Frame(lower_frame, bg="#F5F5F5")
        self.lower_cards_frame.pack(pady=5)
        
        # 出牌区
        self.lower_play_area = tk.Frame(lower_frame, bg="#E0F7FA", 
                                       relief=tk.RAISED, bd=2)
        self.lower_play_area.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        play_title2 = tk.Label(self.lower_play_area, text="出牌区", 
                              font=("Microsoft YaHei", 9),
                              bg="#E0F7FA", fg="#333333")
        play_title2.pack(pady=(5, 0))
        
        self.lower_play_label = tk.Label(self.lower_play_area, text="等待出牌...", 
                                        font=("Microsoft YaHei", 11),
                                        bg="#E0F7FA", fg="#666666",
                                        wraplength=250, justify=tk.CENTER)
        self.lower_play_label.pack(padx=5, pady=5, expand=True)
        
        # 中间：出牌区和地主信息
        center_frame = tk.Frame(main_frame, bg="#F5F5F5")
        center_frame.pack(fill=tk.X, pady=10)
        
        # 玩家自己的出牌区（居中显示）
        my_play_frame = tk.Frame(center_frame, bg="#FFFACD", 
                                 relief=tk.RAISED, bd=3)
        my_play_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=20)
        
        play_title_my = tk.Label(my_play_frame, text="您出牌区", 
                                font=("Microsoft YaHei", 12, "bold"),
                                bg="#FFFACD", fg="#333333")
        play_title_my.pack(pady=(10, 5))
        
        self.my_play_label = tk.Label(my_play_frame, text="等待出牌...", 
                                     font=("Microsoft YaHei", 14),
                                     bg="#FFFACD", fg="#8B4513",
                                     pady=15)
        self.my_play_label.pack(expand=True)
        
        # 地主信息（右侧，带皇冠效果）
        landlord_info_frame = tk.Frame(center_frame, bg="#DC143C", 
                                       relief=tk.RAISED, bd=3)
        landlord_info_frame.pack(side=tk.RIGHT, padx=20)
        
        # 皇冠图标（用文字代替）
        crown_label = tk.Label(landlord_info_frame, text="👑", 
                              font=("Arial", 24),
                              bg="#DC143C", fg="#FFD700")
        crown_label.pack(pady=(10, 5))
        
        self.landlord_info_label = tk.Label(landlord_info_frame, text="地主: 20张", 
                                            font=("Microsoft YaHei", 14, "bold"),
                                            bg="#DC143C", fg="#FFFFFF",
                                            pady=10, padx=20)
        self.landlord_info_label.pack()
        
        # 下方：玩家自己的手牌区域
        bottom_frame = tk.Frame(main_frame, bg="#F5F5F5")
        bottom_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        # 手牌区域
        hand_frame = tk.Frame(bottom_frame, bg="#F5F5F5")
        hand_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 手牌区域（直接使用Frame，不再需要Canvas和滚动条）
        self.hand_frame = tk.Frame(hand_frame, bg="#F5F5F5")
        self.hand_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # 绑定大小改变事件，自动重新布局
        self.hand_frame.bind("<Configure>", self._on_hand_frame_configure)
        
        # 按钮区域 - 分组显示（底部）
        button_frame = tk.Frame(main_frame, bg="#F5F5F5")
        button_frame.pack(fill=tk.X, pady=10)
        
        # 游戏控制按钮组
        control_frame = tk.Frame(button_frame, bg="#F5F5F5")
        control_frame.pack(side=tk.LEFT, padx=20)
        
        self.start_button = tk.Button(control_frame, text="开始新游戏", 
                                     command=self.start_new_game,
                                     font=("Microsoft YaHei", 10),
                                     bg="#4CAF50", fg="white",
                                     relief=tk.RAISED, bd=2,
                                     padx=15, pady=8,
                                     cursor="hand2")
        # 初始状态：显示"开始新游戏"按钮
        self.start_button.pack(side=tk.LEFT, padx=3)
        
        # 抢地主按钮组
        landlord_frame = tk.Frame(button_frame, bg="#F5F5F5")
        landlord_frame.pack(side=tk.LEFT, padx=10)
        
        self.landlord_button = tk.Button(landlord_frame, text="抢地主", 
                                        command=self.become_landlord, 
                                        state=tk.DISABLED,
                                        font=("Microsoft YaHei", 11, "bold"),
                                        bg="#FF6B6B", fg="white",
                                        relief=tk.RAISED, bd=2,
                                        padx=20, pady=8,
                                        cursor="hand2")
        # 初始状态：隐藏"抢地主"和"不抢"按钮
        self.landlord_button.pack(side=tk.LEFT, padx=3)
        self.landlord_button.pack_forget()
        
        self.pass_landlord_button = tk.Button(landlord_frame, text="不抢", 
                                             command=self.pass_landlord, 
                                             state=tk.DISABLED,
                                             font=("Microsoft YaHei", 10),
                                             bg="#95A5A6", fg="white",
                                             relief=tk.RAISED, bd=2,
                                             padx=15, pady=8,
                                             cursor="hand2")
        self.pass_landlord_button.pack(side=tk.LEFT, padx=3)
        self.pass_landlord_button.pack_forget()
        
        # 出牌按钮组（右侧）
        play_frame = tk.Frame(button_frame, bg="#F5F5F5")
        play_frame.pack(side=tk.RIGHT, padx=20)
        
        self.play_button = tk.Button(play_frame, text="出牌", 
                                     command=self.play_selected_cards, 
                                     state=tk.DISABLED,
                                     font=("Microsoft YaHei", 11, "bold"),
                                     bg="#3498DB", fg="white",
                                     relief=tk.RAISED, bd=2,
                                     padx=25, pady=8,
                                     cursor="hand2")
        self.play_button.pack(side=tk.LEFT, padx=3)
        
        self.pass_button = tk.Button(play_frame, text="过", 
                                    command=self.pass_turn, 
                                    state=tk.DISABLED,
                                    font=("Microsoft YaHei", 10),
                                    bg="#95A5A6", fg="white",
                                    relief=tk.RAISED, bd=2,
                                    padx=20, pady=8,
                                    cursor="hand2")
        self.pass_button.pack(side=tk.LEFT, padx=3)
    
    def _on_hand_frame_configure(self, event):
        """当手牌区域大小改变时，重新布局手牌"""
        if self.game:
            self.update_hand_display(self.game.players[0].cards, preserve_selection=True)
    
    def start_new_game(self):
        """开始新游戏"""
        logger.info("=" * 50)
        logger.info("开始新游戏")
        self.game = Game()
        
        # 创建玩家
        human_player = Player("你", is_human=True)
        ai_player1 = Player("电脑1", is_human=False)
        ai_player2 = Player("电脑2", is_human=False)
        
        self.game.add_player(human_player)
        self.game.add_player(ai_player1)
        self.game.add_player(ai_player2)
        logger.info("玩家创建完成")
        
        # 发牌
        self.game.deal_cards()
        
        # 更新UI
        self.update_ui()
        
        # 开始抢地主阶段
        self.status_label.config(text="开始抢地主！", fg="#E74C3C")
        # 隐藏"开始新游戏"按钮，显示"抢地主"和"不抢"按钮
        self.start_button.pack_forget()
        self.landlord_button.pack(side=tk.LEFT, padx=3)
        self.pass_landlord_button.pack(side=tk.LEFT, padx=3)
        self.landlord_button.config(state=tk.NORMAL)
        self.pass_landlord_button.config(state=tk.NORMAL)
        logger.info("进入抢地主阶段")
    
    def become_landlord(self):
        """成为地主"""
        if self.game is None:
            return
        
        # 设置玩家为地主
        human_index = 0
        self.game.set_landlord(human_index)
        
        # 隐藏"抢地主"和"不抢"按钮（游戏已开始）
        self.landlord_button.pack_forget()
        self.pass_landlord_button.pack_forget()
        self.update_ui()
        self.status_label.config(text="你是地主！游戏开始", fg="#27AE60")
        
        # 如果轮到玩家，启用出牌按钮
        if self.game.current_player_index == 0:
            self.play_button.config(state=tk.NORMAL)
            self.pass_button.config(state=tk.DISABLED)
        else:
            self.ai_turn()
    
    def pass_landlord(self):
        """不抢地主"""
        if self.game is None:
            return
        
        # AI决定是否抢地主
        ai_players = [p for p in self.game.players if not p.is_human]
        landlord_set = False
        
        for i, player in enumerate(ai_players):
            if self.ai_player.decide_landlord(player):
                self.game.set_landlord(i + 1)  # +1因为人类玩家是索引0
                landlord_set = True
                self.status_label.config(text=f"{player.name}成为地主！", fg="#27AE60")
                break
        
        if not landlord_set:
            # 如果都不抢，随机选一个
            import random
            landlord_index = random.randint(1, 2)
            self.game.set_landlord(landlord_index)
            self.status_label.config(text=f"{self.game.players[landlord_index].name}成为地主！", fg="#27AE60")
        
        # 隐藏"抢地主"和"不抢"按钮（游戏已开始）
        self.landlord_button.pack_forget()
        self.pass_landlord_button.pack_forget()
        self.update_ui()
        
        # 开始游戏
        if self.game.current_player_index == 0:
            self.play_button.config(state=tk.NORMAL)
            self.pass_button.config(state=tk.DISABLED)
        else:
            self.ai_turn()
    
    def update_ui(self):
        """更新UI显示"""
        if self.game is None:
            return
        
        # 更新玩家信息
        players = self.game.players
        human_player = players[0]  # 玩家自己
        upper_player = players[2]  # 上家（电脑2）
        lower_player = players[1]  # 下家（电脑1）
        
        # 更新角色信息
        role_human = "地主" if human_player.is_landlord else "农民"
        role_upper = "地主" if upper_player.is_landlord else "农民"
        role_lower = "地主" if lower_player.is_landlord else "农民"
        
        # 更新上家信息
        self.upper_player_label.config(text=f"{upper_player.name}({role_upper}): {upper_player.card_count()}张")
        self._update_opponent_cards(2, self.upper_cards_frame, upper_player.card_count())
        
        # 更新下家信息
        self.lower_player_label.config(text=f"{lower_player.name}({role_lower}): {lower_player.card_count()}张")
        self._update_opponent_cards(1, self.lower_cards_frame, lower_player.card_count())
        
        # 更新玩家信息（右上角）
        self.player_info_label.config(text=f"你({role_human}): {human_player.card_count()}张")
        
        # 更新地主信息和头像
        if human_player.is_landlord:
            self.landlord_info_label.config(text=f"地主: {human_player.card_count()}张", 
                                           bg="#DC143C", fg="#FFFFFF")
            # 更新地主头像
            if self.images.get('landlord'):
                self.landlord_avatar_label.config(image=self.images['landlord'])
        else:
            # 检查其他玩家是否是地主
            for i, player in enumerate(players):
                if player.is_landlord:
                    self.landlord_info_label.config(text=f"{player.name}(地主): {player.card_count()}张",
                                                   bg="#DC143C", fg="#FFFFFF")
                    # 更新地主头像
                    if self.images.get('landlord'):
                        self.landlord_avatar_label.config(image=self.images['landlord'])
                    break
        
        # 更新农民头像
        if not upper_player.is_landlord and self.images.get('farmer'):
            self.upper_avatar_label.config(image=self.images['farmer'])
        elif upper_player.is_landlord and self.images.get('landlord'):
            self.upper_avatar_label.config(image=self.images['landlord'])
        
        if not lower_player.is_landlord and self.images.get('farmer'):
            self.lower_avatar_label.config(image=self.images['farmer'])
        elif lower_player.is_landlord and self.images.get('landlord'):
            self.lower_avatar_label.config(image=self.images['landlord'])
        
        # 更新手牌显示
        self.update_hand_display(human_player.cards)
        
        # 更新每个玩家的出牌区
        self._update_player_play_area(0, self.my_play_label, "#FFFACD", "#8B4513")  # 玩家自己
        self._update_player_play_area(1, self.lower_play_label, "#E0F7FA", "#006064")  # 下家
        self._update_player_play_area(2, self.upper_play_label, "#FFE4E1", "#B71C1C")  # 上家
    
    def _update_opponent_cards(self, player_index: int, frame: tk.Frame, card_count: int):
        """更新对手的卡牌背面显示"""
        # 清空现有卡片
        for widget in frame.winfo_children():
            widget.destroy()
        
        # 使用图像或文本显示卡牌背面
        if self.images.get('card_back'):
            # 使用图像
            cards_per_row = 10
            row = 0
            col = 0
            
            frame_bg = frame.cget('bg') if hasattr(frame, 'cget') else "#F5F5F5"
            for i in range(min(card_count, 20)):  # 最多显示20张
                card_back = tk.Label(frame, image=self.images['card_back'], bg=frame_bg)
                card_back.grid(row=row, column=col, padx=1, pady=1)
                
                col += 1
                if col >= cards_per_row:
                    col = 0
                    row += 1
            
            # 如果超过20张，显示数字
            if card_count > 20:
                more_label = tk.Label(frame, text=f"+{card_count - 20}", 
                                    font=("Microsoft YaHei", 10, "bold"),
                                    bg=frame.cget('bg') if hasattr(frame, 'cget') else "#2D5016", 
                                    fg="#90EE90")
                more_label.grid(row=row, column=col, padx=5)
        else:
            # 使用文本图标
            cards_per_row = 10
            row = 0
            col = 0
            
            for i in range(min(card_count, 20)):  # 最多显示20张
                frame_bg = frame.cget('bg') if hasattr(frame, 'cget') else "#F5F5F5"
                card_back = tk.Label(frame, text="🂠", 
                                   font=("Arial", 16),
                                   bg=frame_bg, fg="#4169E1")
                card_back.grid(row=row, column=col, padx=1)
                
                col += 1
                if col >= cards_per_row:
                    col = 0
                    row += 1
            
            # 如果超过20张，显示数字
            if card_count > 20:
                more_label = tk.Label(frame, text=f"+{card_count - 20}", 
                                    font=("Microsoft YaHei", 10, "bold"),
                                    bg=frame.cget('bg') if hasattr(frame, 'cget') else "#2D5016", 
                                    fg="#90EE90")
                more_label.grid(row=row, column=col, padx=5)
    
    def _update_player_play_area(self, player_index: int, label: tk.Label, bg_color: str, fg_color: str):
        """更新指定玩家的出牌区"""
        player = self.game.players[player_index]
        display_lines = []
        text_color = fg_color
        
        # 只显示当前一轮中该玩家的出牌记录
        # current_round_plays 只包含当前一轮的记录，新轮开始时会清空
        # 确保只显示当前轮的数据，不显示历史记录
        current_round_data = []
        for play_player_index, card_type_name, cards in self.game.current_round_plays:
            if play_player_index == player_index:
                current_round_data.append((card_type_name, cards))
        
        # 调试：记录当前轮的数据
        logger.debug(f"更新玩家 {player.name} 的出牌区，current_round_plays长度: {len(self.game.current_round_plays)}, 该玩家记录数: {len(current_round_data)}")
        
        # 只显示当前轮的数据（只显示最后一次出牌，不显示同一轮多次出牌）
        # 因为同一轮中，每个玩家最多出一次牌
        if current_round_data:
            # 只显示最后一次出牌
            card_type_name, cards = current_round_data[-1]
            cards_str = "  ".join(str(c) for c in cards)
            display_lines.append(f"{card_type_name}: {cards_str}")
        
        # 如果当前轮有出牌记录，显示出牌
        # 如果当前轮没有出牌，检查是否过牌
        if not display_lines:
            # 优先检查是否过牌（过牌状态优先于等待状态）
            if player_index in self.game.last_pass_players:
                display_lines.append("过牌")
                text_color = "#666666"
            else:
                display_lines.append("等待出牌...")
                text_color = "#999999"
        # 如果当前轮有出牌记录，但玩家也过牌了，说明过牌后出牌被清除了，应该显示过牌
        elif player_index in self.game.last_pass_players:
            # 如果玩家过牌了，即使之前有出牌记录，也应该显示过牌（因为过牌时已清除出牌记录）
            display_lines = ["过牌"]
            text_color = "#666666"
        
        display_text = "\n".join(display_lines) if display_lines else "等待出牌..."
        label.config(text=display_text, fg=text_color)
    
    def update_hand_display(self, cards: List[Card], preserve_selection: bool = False):
        """更新手牌显示"""
        # 保存当前选中的牌（如果需要）
        if preserve_selection:
            old_selected = self.selected_cards.copy()
        else:
            old_selected = []
            self.selected_cards = []
        
        # 清空现有按钮
        for widget in self.hand_frame.winfo_children():
            widget.destroy()
        
        # 如果没有手牌，显示提示
        if not cards:
            no_cards_label = ttk.Label(self.hand_frame, text="暂无手牌", font=("Arial", 12))
            no_cards_label.pack()
            return
        
        # 获取手牌区域可用尺寸
        self.hand_frame.update_idletasks()
        frame_width = self.hand_frame.winfo_width()
        frame_height = self.hand_frame.winfo_height()
        
        # 如果区域还没有尺寸，使用默认值
        if frame_width < 10:
            frame_width = 1200
        if frame_height < 10:
            frame_height = 100
        
        # 计算按钮尺寸和布局
        # 按钮之间的间距
        padx = 2
        pady = 2
        
        # 估算按钮尺寸（根据字体大小）
        font_size = 9
        btn_width = 60  # 估算宽度
        btn_height = 30  # 估算高度
        
        # 计算每行能放多少张牌
        cards_per_row = max(1, int((frame_width - padx * 2) / (btn_width + padx)))
        
        # 计算需要多少行
        total_rows = (len(cards) + cards_per_row - 1) // cards_per_row
        
        # 根据行数调整按钮高度，使所有牌能显示
        if total_rows > 0:
            available_height_per_row = (frame_height - pady * 2) / total_rows - pady
            btn_height = max(25, min(40, int(available_height_per_row)))
        
        # 根据每行牌数调整按钮宽度
        available_width_per_card = (frame_width - padx * 2) / cards_per_row - padx
        btn_width = max(50, min(80, int(available_width_per_card)))
        
        # 使用网格布局
        row = 0
        col = 0
        
        # 创建手牌按钮
        for i, card in enumerate(cards):
            is_selected = card in old_selected
            
            # 创建按钮，选中状态用特殊标记
            btn_text = f"[{str(card)}]" if is_selected else str(card)
            
            # 根据花色设置颜色
            card_color = self._get_card_color(card)
            
            btn = tk.Button(
                self.hand_frame,
                text=btn_text,
                command=lambda c=card: self.toggle_card_selection(c),
                width=max(4, btn_width // 8),  # 调整宽度
                height=max(1, btn_height // 20),  # 调整高度
                relief=tk.SUNKEN if is_selected else tk.RAISED,
                bg="#90EE90" if is_selected else card_color,
                fg="#000000" if is_selected else self._get_text_color(card),
                font=("Microsoft YaHei", min(10, max(7, font_size))),
                bd=1,
                cursor="hand2",
                padx=2,
                pady=2
            )
            btn.grid(row=row, column=col, padx=padx, pady=pady, sticky="nsew")
            
            # 更新行列位置
            col += 1
            if col >= cards_per_row:
                col = 0
                row += 1
        
        # 配置网格权重，使按钮均匀分布
        for i in range(cards_per_row):
            self.hand_frame.columnconfigure(i, weight=1)
        for i in range(total_rows):
            self.hand_frame.rowconfigure(i, weight=1)
    
    def _get_card_color(self, card: Card) -> str:
        """根据花色获取卡牌背景颜色"""
        from card import Suit
        if card.suit == Suit.SPADE:
            return "#E8E8E8"  # 浅灰色（黑桃）
        elif card.suit == Suit.HEART:
            return "#FFE4E1"  # 浅红色（红桃）
        elif card.suit == Suit.DIAMOND:
            return "#FFE4E1"  # 浅红色（方块）
        elif card.suit == Suit.CLUB:
            return "#E8E8E8"  # 浅灰色（梅花）
        else:  # JOKER
            return "#FFFACD"  # 浅黄色（王牌）
    
    def _get_text_color(self, card: Card) -> str:
        """根据花色获取文字颜色"""
        from card import Suit
        if card.suit == Suit.HEART or card.suit == Suit.DIAMOND:
            return "#DC143C"  # 深红色
        elif card.suit == Suit.JOKER:
            return "#8B0000"  # 深红色（王牌）
        else:
            return "#000000"  # 黑色
    
    
    def toggle_card_selection(self, card: Card):
        """切换牌的选中状态"""
        if card in self.selected_cards:
            self.selected_cards.remove(card)
        else:
            self.selected_cards.append(card)
        
        # 更新按钮显示，保留选择状态
        if self.game:
            self.update_hand_display(self.game.players[0].cards, preserve_selection=True)
    
    def play_selected_cards(self):
        """出选中的牌"""
        if not self.selected_cards or self.game is None:
            messagebox.showwarning("提示", "请选择要出的牌")
            return
        
        if self.game.current_player_index != 0:
            messagebox.showwarning("提示", "还没轮到您出牌")
            return
        
        success, message = self.game.play_cards(self.selected_cards)
        
        if success:
            self.selected_cards = []
            # 更新整个UI（包括手牌、玩家信息、出牌区等）
            self.update_ui()
            
            if self.game.game_over:
                messagebox.showinfo("游戏结束", message)
                # 游戏结束，显示"开始新游戏"按钮
                self.start_button.pack(side=tk.LEFT, padx=3)
                self.play_button.config(state=tk.DISABLED)
                self.pass_button.config(state=tk.DISABLED)
            else:
                # 转到AI回合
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
        
        # 延迟执行，让玩家看到AI出牌
        self.root.after(1000, self._execute_ai_turn)
    
    def _execute_ai_turn(self):
        """执行AI出牌"""
        if self.game is None or self.game.game_over:
            return
        
        current_player = self.game.get_current_player()
        
        if current_player.is_human:
            # 轮到玩家
            self.play_button.config(state=tk.NORMAL)
            if self.game.last_player_index != self.game.current_player_index:
                self.pass_button.config(state=tk.NORMAL)
            self.status_label.config(text="轮到您出牌", fg="#3498DB")
            return
        
        # AI出牌
        cards = self.ai_player.choose_cards(self.game, current_player)
        
        if cards:
            success, message = self.game.play_cards(cards)
            if success:
                self.update_ui()
                if self.game.game_over:
                    messagebox.showinfo("游戏结束", message)
                    # 游戏结束，显示"开始新游戏"按钮
                    self.start_button.pack(side=tk.LEFT, padx=3)
                    self.play_button.config(state=tk.DISABLED)
                    self.pass_button.config(state=tk.DISABLED)
                    return
        
        else:
            # AI过牌
            if self.game.pass_turn():
                # 立即更新UI显示过牌信息
                self.update_ui()
                # 延迟一下让用户看到过牌信息
                self.root.after(500, lambda: self._continue_after_pass())
                return
        
        # 继续下一个玩家
        self._continue_after_pass()
    
    def _continue_after_pass(self):
        """过牌后继续游戏"""
        if self.game is None or self.game.game_over:
            return
        
        if not self.game.game_over:
            if self.game.current_player_index == 0:
                # 轮到玩家
                self.play_button.config(state=tk.NORMAL)
                if self.game.last_player_index != self.game.current_player_index:
                    self.pass_button.config(state=tk.NORMAL)
                else:
                    self.pass_button.config(state=tk.DISABLED)
                self.status_label.config(text="轮到您出牌", fg="#3498DB")
            else:
                # 继续AI回合
                self.ai_turn()


def main():
    """主函数"""
    root = tk.Tk()
    app = LandlordGameGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()

