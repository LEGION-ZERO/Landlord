"""
牌型识别模块
"""
from typing import List, Tuple, Optional
from card import Card, Rank


class CardType:
    """牌型枚举"""
    SINGLE = "单牌"
    PAIR = "对子"
    TRIPLE = "三张"
    TRIPLE_WITH_SINGLE = "三带一"
    TRIPLE_WITH_PAIR = "三带二"
    STRAIGHT = "顺子"
    PAIR_STRAIGHT = "连对"
    TRIPLE_STRAIGHT = "飞机"
    TRIPLE_STRAIGHT_WITH_SINGLES = "飞机带单"
    TRIPLE_STRAIGHT_WITH_PAIRS = "飞机带对"
    BOMB = "炸弹"
    ROCKET = "火箭"


def analyze_cards(cards: List[Card]) -> Optional[Tuple[str, int, List[Card]]]:
    """
    分析牌型
    返回: (牌型名称, 权重值, 关键牌列表) 或 None（无效牌型）
    权重值用于比较大小
    """
    if not cards:
        return None
    
    sorted_cards = sorted(cards)
    card_count = len(sorted_cards)
    
    # 统计每个点数的数量
    rank_count = {}
    for card in sorted_cards:
        rank = card.rank.value
        rank_count[rank] = rank_count.get(rank, 0) + 1
    
    # 火箭（双王）
    if card_count == 2 and all(c.suit.value == "JOKER" for c in sorted_cards):
        return (CardType.ROCKET, 9999, sorted_cards)
    
    # 炸弹（四张相同点数）
    if card_count == 4 and len(rank_count) == 1:
        return (CardType.BOMB, sorted_cards[0].rank.value + 1000, sorted_cards)
    
    # 单牌
    if card_count == 1:
        return (CardType.SINGLE, sorted_cards[0].rank.value, sorted_cards)
    
    # 对子
    if card_count == 2 and len(rank_count) == 1:
        return (CardType.PAIR, sorted_cards[0].rank.value, sorted_cards)
    
    # 三张
    if card_count == 3 and len(rank_count) == 1:
        return (CardType.TRIPLE, sorted_cards[0].rank.value, sorted_cards)
    
    # 三带一
    if card_count == 4:
        counts = sorted(rank_count.values())
        if counts == [1, 3]:
            triple_rank = max(rank_count.items(), key=lambda x: x[1])[0]
            return (CardType.TRIPLE_WITH_SINGLE, triple_rank, sorted_cards)
    
    # 三带二
    if card_count == 5:
        counts = sorted(rank_count.values())
        if counts == [2, 3]:
            triple_rank = max(rank_count.items(), key=lambda x: x[1])[0]
            return (CardType.TRIPLE_WITH_PAIR, triple_rank, sorted_cards)
    
    # 顺子（至少5张连续单牌，不能包含2和王）
    if card_count >= 5:
        ranks = sorted(rank_count.keys())
        # 检查是否连续且不包含2和王
        if all(r < 15 for r in ranks):  # 2是15，王是16和17
            if len(ranks) == card_count:  # 每张牌点数不同
                if ranks[-1] - ranks[0] == card_count - 1:  # 连续
                    return (CardType.STRAIGHT, ranks[-1], sorted_cards)
    
    # 连对（至少3对连续对子）
    if card_count >= 6 and card_count % 2 == 0:
        pairs = [r for r, count in rank_count.items() if count == 2]
        if len(pairs) >= 3 and len(pairs) * 2 == card_count:
            pairs.sort()
            if all(r < 15 for r in pairs):  # 不包含2和王
                if pairs[-1] - pairs[0] == len(pairs) - 1:  # 连续
                    return (CardType.PAIR_STRAIGHT, pairs[-1], sorted_cards)
    
    # 飞机（至少2组连续三张）
    if card_count >= 6:
        triples = [r for r, count in rank_count.items() if count == 3]
        if len(triples) >= 2:
            triples.sort()
            if all(r < 15 for r in triples):  # 不包含2和王
                if triples[-1] - triples[0] == len(triples) - 1:  # 连续
                    # 检查是否带牌
                    remaining = card_count - len(triples) * 3
                    if remaining == 0:
                        return (CardType.TRIPLE_STRAIGHT, triples[-1], sorted_cards)
                    elif remaining == len(triples):  # 带单
                        singles = [r for r, count in rank_count.items() if count == 1]
                        if len(singles) == len(triples):
                            return (CardType.TRIPLE_STRAIGHT_WITH_SINGLES, triples[-1], sorted_cards)
                    elif remaining == len(triples) * 2:  # 带对
                        pairs = [r for r, count in rank_count.items() if count == 2]
                        if len(pairs) == len(triples):
                            return (CardType.TRIPLE_STRAIGHT_WITH_PAIRS, triples[-1], sorted_cards)
    
    return None


def can_beat(last_type: Optional[Tuple[str, int, List[Card]]], 
             current_type: Optional[Tuple[str, int, List[Card]]]) -> bool:
    """
    判断当前牌型是否能压过上家牌型
    """
    if current_type is None:
        return False
    
    if last_type is None:
        return True
    
    last_name, last_weight, _ = last_type
    current_name, current_weight, _ = current_type
    
    # 火箭最大
    if current_name == CardType.ROCKET:
        return True
    
    # 火箭只能被火箭压
    if last_name == CardType.ROCKET:
        return False
    
    # 炸弹可以压非炸弹牌型
    if current_name == CardType.BOMB:
        if last_name == CardType.BOMB:
            return current_weight > last_weight
        return True
    
    # 炸弹只能被更大的炸弹或火箭压
    if last_name == CardType.BOMB:
        return False
    
    # 相同牌型比较权重
    if last_name == current_name:
        return current_weight > last_weight
    
    return False

