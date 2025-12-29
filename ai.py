"""
AI玩家逻辑模块
"""
import random
from typing import List, Optional, Tuple
from card import Card
from card_type import analyze_cards, can_beat, CardType
from game import Game, Player
from logger import logger


class AIPlayer:
    """AI玩家"""
    
    def __init__(self, difficulty: str = "normal"):
        """
        difficulty: "easy", "normal", "hard"
        """
        self.difficulty = difficulty
    
    def choose_cards(self, game: Game, player: Player) -> Optional[List[Card]]:
        """
        选择要出的牌
        返回: 要出的牌列表，如果过牌则返回None
        """
        last_play = game.last_play
        last_player_index = game.last_player_index
        
        logger.debug(f"AI {player.name} 开始决策，当前手牌数: {player.card_count()}")
        
        # 如果上家是自己，必须出牌
        if last_player_index == game.current_player_index:
            cards = self._must_play(player)
            if cards:
                logger.debug(f"AI {player.name} 必须出牌，选择: {[str(c) for c in cards]}")
            return cards
        
        # 如果上家是别人，可以选择过或出牌
        if last_play is None:
            # 没有上家出牌，出最小的牌
            cards = self._play_smallest(player)
            if cards:
                logger.debug(f"AI {player.name} 首出，选择: {[str(c) for c in cards]}")
            return cards
        
        # 尝试压过上家
        cards = self._try_beat(player, last_play)
        if cards:
            logger.debug(f"AI {player.name} 选择出牌压过: {[str(c) for c in cards]}")
            return cards
        
        # 无法压过，过牌
        logger.debug(f"AI {player.name} 选择过牌")
        return None
    
    def _must_play(self, player: Player) -> List[Card]:
        """必须出牌时，出最小的牌"""
        cards = player.cards.copy()
        
        # 优先出单牌
        if len(cards) > 0:
            return [cards[0]]
        
        return []
    
    def _play_smallest(self, player: Player) -> List[Card]:
        """出最小的牌"""
        cards = player.cards.copy()
        if len(cards) > 0:
            return [cards[0]]
        return []
    
    def _try_beat(self, player: Player, last_play: Tuple[str, int, List[Card]]) -> Optional[List[Card]]:
        """尝试压过上家牌型"""
        last_name, last_weight, last_cards = last_play
        player_cards = player.cards.copy()
        
        # 根据难度决定是否出牌
        if self.difficulty == "easy":
            # 简单难度：很少主动出牌
            if random.random() < 0.3:
                return None
        elif self.difficulty == "hard":
            # 困难难度：积极出牌
            pass
        
        # 尝试找到能压过的牌型
        candidates = self._find_beat_cards(player_cards, last_name, last_weight)
        
        if candidates:
            # 根据难度选择策略
            if self.difficulty == "easy":
                # 简单：选择较大的牌
                return max(candidates, key=lambda x: self._get_card_value(x))
            elif self.difficulty == "hard":
                # 困难：选择较小的牌（保留大牌）
                return min(candidates, key=lambda x: self._get_card_value(x))
            else:
                # 普通：随机选择
                return random.choice(candidates) if candidates else None
        
        return None
    
    def _find_beat_cards(self, cards: List[Card], last_type: str, last_weight: int) -> List[List[Card]]:
        """找到所有能压过上家的牌型组合"""
        candidates = []
        
        # 生成所有可能的出牌组合（简化版，只考虑常见牌型）
        from itertools import combinations
        
        # 单牌
        if last_type == CardType.SINGLE:
            for card in cards:
                if card.rank.value > last_weight:
                    candidates.append([card])
        
        # 对子
        elif last_type == CardType.PAIR:
            rank_count = {}
            for card in cards:
                rank = card.rank.value
                rank_count[rank] = rank_count.get(rank, 0) + 1
            
            for rank, count in rank_count.items():
                if count >= 2 and rank > last_weight:
                    pair_cards = [c for c in cards if c.rank.value == rank][:2]
                    candidates.append(pair_cards)
        
        # 三张
        elif last_type == CardType.TRIPLE:
            rank_count = {}
            for card in cards:
                rank = card.rank.value
                rank_count[rank] = rank_count.get(rank, 0) + 1
            
            for rank, count in rank_count.items():
                if count >= 3 and rank > last_weight:
                    triple_cards = [c for c in cards if c.rank.value == rank][:3]
                    candidates.append(triple_cards)
        
        # 炸弹（可以压任何非炸弹牌型）
        if last_type != CardType.BOMB and last_type != CardType.ROCKET:
            # 寻找炸弹
            rank_count = {}
            for card in cards:
                rank = card.rank.value
                rank_count[rank] = rank_count.get(rank, 0) + 1
            
            for rank, count in rank_count.items():
                if count == 4:
                    bomb_cards = [c for c in cards if c.rank.value == rank]
                    candidates.append(bomb_cards)
            
            # 火箭
            jokers = [c for c in cards if c.suit.value == "JOKER"]
            if len(jokers) == 2:
                candidates.append(jokers)
        
        # 验证每个候选牌型
        valid_candidates = []
        last_play_tuple = (last_type, last_weight, [])
        for candidate in candidates:
            card_type = analyze_cards(candidate)
            if card_type and can_beat(last_play_tuple, card_type):
                valid_candidates.append(candidate)
        
        return valid_candidates
    
    def _get_card_value(self, cards: List[Card]) -> int:
        """计算牌的总价值（用于AI决策）"""
        return sum(c.rank.value for c in cards)
    
    def decide_landlord(self, player: Player) -> bool:
        """决定是否抢地主"""
        # 简单策略：根据手牌质量决定
        cards = player.cards
        if len(cards) < 17:
            logger.debug(f"AI {player.name} 手牌不足17张，不抢地主")
            return False
        
        # 计算手牌质量（大牌数量）
        high_cards = sum(1 for c in cards if c.rank.value >= 14)  # A及以上
        pairs = self._count_pairs(cards)
        triples = self._count_triples(cards)
        
        # 有大牌、对子或三张，倾向于抢地主
        score = high_cards * 2 + pairs + triples * 2
        
        threshold = 8 if self.difficulty == "easy" else (6 if self.difficulty == "hard" else 7)
        decision = score >= threshold
        
        logger.info(f"AI {player.name} 抢地主决策: 大牌={high_cards}, 对子={pairs}, 三张={triples}, 得分={score}, 阈值={threshold}, 决定={'抢' if decision else '不抢'}")
        
        return decision
    
    def _count_pairs(self, cards: List[Card]) -> int:
        """统计对子数量"""
        rank_count = {}
        for card in cards:
            rank = card.rank.value
            rank_count[rank] = rank_count.get(rank, 0) + 1
        return sum(1 for count in rank_count.values() if count >= 2)
    
    def _count_triples(self, cards: List[Card]) -> int:
        """统计三张数量"""
        rank_count = {}
        for card in cards:
            rank = card.rank.value
            rank_count[rank] = rank_count.get(rank, 0) + 1
        return sum(1 for count in rank_count.values() if count >= 3)

