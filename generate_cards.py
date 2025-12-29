"""
生成卡牌图片脚本
运行此脚本会在 assets/images/cards/ 目录下生成所有卡牌图片
"""
from PIL import Image, ImageDraw, ImageFont
import os

# 创建输出目录
output_dir = "assets/images/cards"
os.makedirs(output_dir, exist_ok=True)

# 卡牌尺寸
CARD_WIDTH = 200
CARD_HEIGHT = 300

# 颜色定义
COLORS = {
    'spade': (0, 0, 0),      # 黑桃 - 黑色
    'heart': (220, 20, 60),  # 红桃 - 红色
    'diamond': (220, 20, 60), # 方块 - 红色
    'club': (0, 0, 0),       # 梅花 - 黑色
    'background': (255, 255, 255),  # 白色背景
    'border': (200, 200, 200),      # 灰色边框
}

def create_card_image(suit_name, rank_name, suit_symbol, rank_symbol):
    """创建一张卡牌图片"""
    # 创建白色背景
    img = Image.new('RGB', (CARD_WIDTH, CARD_HEIGHT), COLORS['background'])
    draw = ImageDraw.Draw(img)
    
    # 绘制边框
    border_width = 3
    draw.rectangle(
        [border_width, border_width, CARD_WIDTH - border_width, CARD_HEIGHT - border_width],
        outline=COLORS['border'],
        width=border_width
    )
    
    # 获取颜色
    color = COLORS[suit_name]
    
    # 尝试加载字体，如果失败则使用默认字体
    try:
        # Windows系统字体
        font_large = ImageFont.truetype("arial.ttf", 48)
        font_medium = ImageFont.truetype("arial.ttf", 36)
        font_small = ImageFont.truetype("arial.ttf", 24)
    except:
        try:
            # Linux系统字体
            font_large = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 48)
            font_medium = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 36)
            font_small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 24)
        except:
            # 使用默认字体
            font_large = ImageFont.load_default()
            font_medium = ImageFont.load_default()
            font_small = ImageFont.load_default()
    
    # 绘制左上角的点数和花色
    draw.text((15, 15), rank_symbol, fill=color, font=font_medium)
    draw.text((15, 50), suit_symbol, fill=color, font=font_large)
    
    # 绘制右下角的点数和花色（倒置）
    # 需要旋转180度，这里用简单的方法：绘制在右下角
    bbox = draw.textbbox((0, 0), rank_symbol, font=font_medium)
    rank_width = bbox[2] - bbox[0]
    rank_height = bbox[3] - bbox[1]
    
    bbox = draw.textbbox((0, 0), suit_symbol, font=font_large)
    suit_width = bbox[2] - bbox[0]
    suit_height = bbox[3] - bbox[1]
    
    # 右下角（倒置显示）
    draw.text((CARD_WIDTH - 15 - rank_width, CARD_HEIGHT - 15 - rank_height), rank_symbol, fill=color, font=font_medium)
    draw.text((CARD_WIDTH - 15 - suit_width, CARD_HEIGHT - 15 - suit_height - rank_height - 5), suit_symbol, fill=color, font=font_large)
    
    # 绘制中央的大花色符号
    center_x = CARD_WIDTH // 2
    center_y = CARD_HEIGHT // 2
    
    # 根据点数绘制多个花色符号
    if rank_name in ['J', 'Q', 'K', 'A', '2']:
        # 特殊牌：只显示一个大的花色符号
        bbox = draw.textbbox((0, 0), suit_symbol, font=font_large)
        symbol_width = bbox[2] - bbox[0]
        symbol_height = bbox[3] - bbox[1]
        draw.text(
            (center_x - symbol_width // 2, center_y - symbol_height // 2),
            suit_symbol,
            fill=color,
            font=font_large
        )
    else:
        # 数字牌：根据点数显示多个花色符号
        rank_num = int(rank_name)
        if rank_num <= 5:
            # 1-5点：单列显示
            spacing = 40
            start_y = center_y - (rank_num - 1) * spacing // 2
            for i in range(rank_num):
                bbox = draw.textbbox((0, 0), suit_symbol, font=font_medium)
                symbol_width = bbox[2] - bbox[0]
                symbol_height = bbox[3] - bbox[1]
                draw.text(
                    (center_x - symbol_width // 2, start_y + i * spacing - symbol_height // 2),
                    suit_symbol,
                    fill=color,
                    font=font_medium
                )
        else:
            # 6-10点：两列显示
            spacing = 35
            cols = 2
            rows = (rank_num + 1) // 2
            start_y = center_y - (rows - 1) * spacing // 2
            col_width = 50
            
            symbol_count = 0
            for row in range(rows):
                for col in range(cols):
                    if symbol_count < rank_num:
                        x = center_x - col_width // 2 + col * col_width
                        y = start_y + row * spacing
                        bbox = draw.textbbox((0, 0), suit_symbol, font=font_medium)
                        symbol_width = bbox[2] - bbox[0]
                        symbol_height = bbox[3] - bbox[1]
                        draw.text(
                            (x - symbol_width // 2, y - symbol_height // 2),
                            suit_symbol,
                            fill=color,
                            font=font_medium
                        )
                        symbol_count += 1
    
    return img

def create_joker_image(is_big=False):
    """创建王牌图片"""
    img = Image.new('RGB', (CARD_WIDTH, CARD_HEIGHT), COLORS['background'])
    draw = ImageDraw.Draw(img)
    
    # 绘制边框（王牌用特殊颜色）
    border_width = 3
    border_color = (255, 215, 0) if is_big else (128, 128, 128)  # 大王金色，小王灰色
    draw.rectangle(
        [border_width, border_width, CARD_WIDTH - border_width, CARD_HEIGHT - border_width],
        outline=border_color,
        width=border_width
    )
    
    try:
        font_large = ImageFont.truetype("arial.ttf", 60)
        font_medium = ImageFont.truetype("arial.ttf", 36)
    except:
        try:
            font_large = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 60)
            font_medium = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 36)
        except:
            font_large = ImageFont.load_default()
            font_medium = ImageFont.load_default()
    
    # 绘制"JOKER"文字
    joker_text = "JOKER"
    center_x = CARD_WIDTH // 2
    center_y = CARD_HEIGHT // 2
    
    bbox = draw.textbbox((0, 0), joker_text, font=font_large)
    text_width = bbox[2] - bbox[0]
    text_height = bbox[3] - bbox[1]
    
    draw.text(
        (center_x - text_width // 2, center_y - text_height // 2 - 30),
        joker_text,
        fill=(0, 0, 0),
        font=font_large
    )
    
    # 绘制大小王标识
    size_text = "大王" if is_big else "小王"
    bbox = draw.textbbox((0, 0), size_text, font=font_medium)
    text_width = bbox[2] - bbox[0]
    text_height = bbox[3] - bbox[1]
    
    draw.text(
        (center_x - text_width // 2, center_y - text_height // 2 + 40),
        size_text,
        fill=(220, 20, 60) if is_big else (0, 0, 0),
        font=font_medium
    )
    
    return img

def main():
    """生成所有卡牌图片"""
    print("开始生成卡牌图片...")
    
    # 花色定义
    suits = {
        'spade': '♠',
        'heart': '♥',
        'diamond': '♦',
        'club': '♣'
    }
    
    # 点数定义
    ranks = {
        '3': '3', '4': '4', '5': '5', '6': '6', '7': '7',
        '8': '8', '9': '9', '10': '10',
        'J': 'J', 'Q': 'Q', 'K': 'K', 'A': 'A', '2': '2'
    }
    
    # 生成普通牌（52张）
    count = 0
    for suit_name, suit_symbol in suits.items():
        for rank_name, rank_symbol in ranks.items():
            img = create_card_image(suit_name, rank_name, suit_symbol, rank_symbol)
            filename = f"{suit_name}_{rank_name}.png"
            filepath = os.path.join(output_dir, filename)
            img.save(filepath, "PNG")
            count += 1
            print(f"已生成: {filename} ({count}/54)")
    
    # 生成王牌（2张）
    # 小王
    img = create_joker_image(is_big=False)
    filepath = os.path.join(output_dir, "joker_little.png")
    img.save(filepath, "PNG")
    count += 1
    print(f"已生成: joker_little.png ({count}/54)")
    
    # 大王
    img = create_joker_image(is_big=True)
    filepath = os.path.join(output_dir, "joker_big.png")
    img.save(filepath, "PNG")
    count += 1
    print(f"已生成: joker_big.png ({count}/54)")
    
    print(f"\n完成！共生成 {count} 张卡牌图片")
    print(f"图片保存在: {os.path.abspath(output_dir)}")

if __name__ == "__main__":
    main()

