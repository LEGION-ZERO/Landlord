"""
游戏核心逻辑模块
"""
import random
from typing import List, Optional, Tuple
from card import Card, create_deck
from card_type import analyze_cards, can_beat, CardType
from logger import logger


class Player:
    """玩家类"""
    
    def __init__(self, name: str, is_human: bool = False):
        self.name = name
        self.is_human = is_human
        self.cards: List[Card] = []
        self.is_landlord = False  # 是否是地主
    
    def add_cards(self, cards: List[Card]):
        """添加手牌"""
        self.cards.extend(cards)
        self.cards.sort()
    
    def remove_cards(self, cards: List[Card]):
        """移除手牌"""
        for card in cards:
            if card in self.cards:
                self.cards.remove(card)
        self.cards.sort()
    
    def has_cards(self, cards: List[Card]) -> bool:
        """检查是否拥有这些牌"""
        temp_cards = self.cards.copy()
        for card in cards:
            if card in temp_cards:
                temp_cards.remove(card)
            else:
                return False
        return True
    
    def card_count(self) -> int:
        """返回手牌数量"""
        return len(self.cards)
    
    def __str__(self):
        role = "地主" if self.is_landlord else "农民"
        return f"{self.name}({role})"


class Game:
    """游戏类"""
    
    def __init__(self):
        self.players: List[Player] = []
        self.deck: List[Card] = []
        self.landlord_cards: List[Card] = []  # 地主牌
        self.current_player_index = 0
        self.last_play: Optional[Tuple[str, int, List[Card]]] = None  # 上家出的牌
        self.last_player_index = -1  # 上家出牌的玩家索引
        self.last_pass_players: List[int] = []  # 最近过牌的玩家索引列表
        self.current_round_plays: List[Tuple[int, str, List[Card]]] = []  # 当前一轮的出牌记录 [(玩家索引, 牌型, 牌)]
        self.round_start_player_index = -1  # 当前轮开始出牌的玩家索引
        self.game_over = False
        self.winner: Optional[Player] = None
    
    def add_player(self, player: Player):
        """添加玩家"""
        self.players.append(player)
    
    def deal_cards(self):
        """发牌"""
        logger.info("=" * 50)
        logger.info("开始发牌")
        self.deck = create_deck()
        random.shuffle(self.deck)
        logger.debug(f"洗牌完成，共{len(self.deck)}张牌")
        
        # 每人17张，剩余3张作为地主牌
        for i in range(17):
            for player in self.players:
                if len(self.deck) > 0:
                    player.add_cards([self.deck.pop()])
        
        # 保存地主牌（剩余3张）
        self.landlord_cards = self.deck.copy()
        
        # 记录发牌结果
        for player in self.players:
            logger.info(f"{player.name} 获得 {player.card_count()} 张手牌")
        logger.info(f"地主牌: {[str(c) for c in self.landlord_cards]}")
    
    def set_landlord(self, player_index: int):
        """设置地主"""
        landlord = self.players[player_index]
        logger.info("=" * 50)
        logger.info(f"{landlord.name} 成为地主！")
        
        for i, player in enumerate(self.players):
            player.is_landlord = (i == player_index)
        
        # 地主获得地主牌
        landlord_cards_str = [str(c) for c in self.landlord_cards]
        self.players[player_index].add_cards(self.landlord_cards)
        logger.info(f"地主获得地主牌: {landlord_cards_str}")
        logger.info(f"地主现在有 {self.players[player_index].card_count()} 张手牌")
        self.landlord_cards = []
        self.current_player_index = player_index
        logger.info(f"当前玩家: {landlord.name}")
    
    def get_current_player(self) -> Player:
        """获取当前玩家"""
        return self.players[self.current_player_index]
    
    def play_cards(self, cards: List[Card]) -> Tuple[bool, str]:
        """
        出牌
        返回: (是否成功, 错误信息)
        """
        current_player = self.get_current_player()
        cards_str = [str(c) for c in cards]
        
        logger.debug(f"{current_player.name} 尝试出牌: {cards_str}")
        
        # 检查玩家是否拥有这些牌
        if not current_player.has_cards(cards):
            logger.warning(f"{current_player.name} 没有这些牌: {cards_str}")
            return (False, "您没有这些牌")
        
        # 分析牌型
        card_type = analyze_cards(cards)
        if card_type is None:
            logger.warning(f"{current_player.name} 出的牌型无效: {cards_str}")
            return (False, "无效的牌型")
        
        card_type_name, card_type_weight, _ = card_type
        logger.debug(f"牌型分析: {card_type_name}, 权重: {card_type_weight}")
        
        # 检查是否能压过上家
        if self.last_play is not None and self.last_player_index != self.current_player_index:
            last_name, last_weight, _ = self.last_play
            if not can_beat(self.last_play, card_type):
                logger.info(f"{current_player.name} 无法压过上家的 {last_name} (权重: {last_weight})")
                return (False, "无法压过上家的牌")
            logger.info(f"{current_player.name} 压过了上家的 {last_name}")
        
        # 出牌成功
        current_player.remove_cards(cards)
        
        # 判断是否新的一轮开始
        # 情况1: 如果上家是自己，说明其他人都过牌了，这是新的一轮
        # 情况2: 如果所有其他玩家都在过牌列表中，说明其他人都过牌了，这是新的一轮
        # 情况3: 如果当前轮没有记录且没有过牌记录，这是游戏刚开始的第一轮
        other_players = [i for i in range(len(self.players)) if i != self.current_player_index]
        all_others_passed = len(other_players) > 0 and all(i in self.last_pass_players for i in other_players)
        is_new_round = (self.last_player_index == self.current_player_index) or all_others_passed or (len(self.current_round_plays) == 0 and len(self.last_pass_players) == 0)
        
        # 如果新的一轮开始，清空当前轮记录
        if is_new_round:
            logger.info(f"新的一轮开始，由 {current_player.name} 开始，清空上一轮出牌记录")
            self.current_round_plays = []
            self.last_pass_players = []
            self.round_start_player_index = self.current_player_index
        
        # 更新上家信息
        self.last_play = card_type
        self.last_player_index = self.current_player_index
        
        # 记录当前出牌
        card_type_name, card_type_weight, _ = card_type
        self.current_round_plays.append((self.current_player_index, card_type_name, cards))
        
        logger.info(f"{current_player.name} 出牌: {card_type_name} - {cards_str}")
        logger.info(f"{current_player.name} 剩余 {current_player.card_count()} 张手牌")
        
        # 检查是否获胜
        if current_player.card_count() == 0:
            self.game_over = True
            self.winner = current_player
            logger.info("=" * 50)
            logger.info(f"🎉 {current_player.name} 获胜！")
            logger.info("=" * 50)
            return (True, f"{current_player.name}获胜！")
        
        # 转到下一个玩家
        self.next_player()
        next_player = self.get_current_player()
        logger.info(f"轮到 {next_player.name} 出牌")
        
        return (True, "")
    
    def pass_turn(self) -> bool:
        """过牌"""
        current_player = self.get_current_player()
        
        # 如果上家是自己，不能过
        if self.last_player_index == self.current_player_index:
            logger.warning(f"{current_player.name} 必须出牌，不能过")
            return False
        
        logger.info(f"{current_player.name} 过牌")
        # 记录过牌玩家（只记录当前轮的过牌）
        if self.current_player_index not in self.last_pass_players:
            self.last_pass_players.append(self.current_player_index)
        
        # 过牌时，清除该玩家在当前轮的出牌记录
        # 因为过牌意味着不再参与这一轮的竞争
        self.current_round_plays = [
            (p_idx, card_type, cards) 
            for p_idx, card_type, cards in self.current_round_plays 
            if p_idx != self.current_player_index
        ]
        logger.debug(f"玩家 {current_player.name} 过牌，已清除其当前轮出牌记录")
        
        self.next_player()
        next_player = self.get_current_player()
        logger.info(f"轮到 {next_player.name} 出牌")
        return True
    
    def next_player(self):
        """下一个玩家"""
        self.current_player_index = (self.current_player_index + 1) % len(self.players)
    
    def get_game_state(self) -> dict:
        """获取游戏状态"""
        return {
            "current_player": self.current_player_index,
            "last_play": self.last_play,
            "last_player": self.last_player_index,
            "game_over": self.game_over,
            "winner": self.winner.name if self.winner else None,
            "players": [
                {
                    "name": p.name,
                    "card_count": p.card_count(),
                    "is_landlord": p.is_landlord,
                    "is_human": p.is_human
                }
                for p in self.players
            ]
        }

