"""
扑克牌定义模块
"""
from enum import Enum
from typing import List, Tuple


class Suit(Enum):
    """花色"""
    SPADE = "♠"  # 黑桃
    HEART = "♥"  # 红桃
    DIAMOND = "♦"  # 方块
    CLUB = "♣"  # 梅花
    JOKER = "JOKER"  # 王牌


class Rank(Enum):
    """点数"""
    THREE = 3
    FOUR = 4
    FIVE = 5
    SIX = 6
    SEVEN = 7
    EIGHT = 8
    NINE = 9
    TEN = 10
    JACK = 11  # J
    QUEEN = 12  # Q
    KING = 13  # K
    ACE = 14  # A
    TWO = 15  # 2
    LITTLE_JOKER = 16  # 小王
    BIG_JOKER = 17  # 大王


class Card:
    """扑克牌"""
    
    def __init__(self, suit: Suit, rank: Rank):
        self.suit = suit
        self.rank = rank
    
    def __str__(self):
        if self.suit == Suit.JOKER:
            if self.rank == Rank.LITTLE_JOKER:
                return "小王"
            else:
                return "大王"
        
        suit_str = self.suit.value
        rank_str = self._get_rank_str()
        return f"{suit_str}{rank_str}"
    
    def _get_rank_str(self):
        """获取点数的字符串表示"""
        if self.rank == Rank.JACK:
            return "J"
        elif self.rank == Rank.QUEEN:
            return "Q"
        elif self.rank == Rank.KING:
            return "K"
        elif self.rank == Rank.ACE:
            return "A"
        elif self.rank == Rank.TWO:
            return "2"
        else:
            return str(self.rank.value)
    
    def __repr__(self):
        return self.__str__()
    
    def __eq__(self, other):
        if not isinstance(other, Card):
            return False
        return self.suit == other.suit and self.rank == other.rank
    
    def __hash__(self):
        return hash((self.suit, self.rank))
    
    def __lt__(self, other):
        """用于排序"""
        if self.rank.value != other.rank.value:
            return self.rank.value < other.rank.value
        if self.suit == Suit.JOKER or other.suit == Suit.JOKER:
            return False
        return self.suit.value < other.suit.value


def create_deck() -> List[Card]:
    """创建一副完整的扑克牌（54张）"""
    deck = []
    
    # 普通牌（52张）
    for suit in [Suit.SPADE, Suit.HEART, Suit.DIAMOND, Suit.CLUB]:
        for rank in [Rank.THREE, Rank.FOUR, Rank.FIVE, Rank.SIX, Rank.SEVEN,
                     Rank.EIGHT, Rank.NINE, Rank.TEN, Rank.JACK, Rank.QUEEN,
                     Rank.KING, Rank.ACE, Rank.TWO]:
            deck.append(Card(suit, rank))
    
    # 王牌（2张）
    deck.append(Card(Suit.JOKER, Rank.LITTLE_JOKER))
    deck.append(Card(Suit.JOKER, Rank.BIG_JOKER))
    
    return deck

