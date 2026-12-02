# -*- coding: utf-8 -*-
"""营业时段：统一口径。

早期版本写死 9–21 点，导致早班（7 点开门）记不进去，售罄时刻也只能填到 21。
这里集中一处，改这一个数字，补齐算法、缺货率、界面时间轴全部跟着走。
"""

OPEN_H, CLOSE_H = 0, 24
HOURS = tuple(range(OPEN_H, CLOSE_H))


def hm(hour: int) -> str:
    """把小时数字写成 07:00 这样的时刻。"""
    return f"{int(hour):02d}:00"
