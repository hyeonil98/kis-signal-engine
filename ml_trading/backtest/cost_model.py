"""
거래비용 모델 - 수수료, 세금, 슬리피지
"""

import os
import sys
from dataclasses import dataclass
from typing import Optional

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from ml_trading.config.settings import BacktestConfig


@dataclass
class TradeCost:
    """거래비용 상세"""
    commission: float = 0.0  # 수수료
    tax: float = 0.0  # 세금
    slippage: float = 0.0  # 슬리피지

    @property
    def total(self) -> float:
        return self.commission + self.tax + self.slippage


class CostModel:
    """거래비용 모델"""

    def __init__(self, config: Optional[BacktestConfig] = None):
        self.config = config or BacktestConfig()

    def calculate_buy_cost(self, price: float, quantity: int) -> TradeCost:
        """
        매수 시 거래비용 계산

        Args:
            price: 주문 가격
            quantity: 수량

        Returns:
            TradeCost 객체
        """
        trade_value = price * quantity

        return TradeCost(
            commission=trade_value * self.config.commission_rate,
            tax=0.0,  # 매수 시 세금 없음
            slippage=trade_value * self.config.slippage_rate
        )

    def calculate_sell_cost(self, price: float, quantity: int) -> TradeCost:
        """
        매도 시 거래비용 계산

        Args:
            price: 주문 가격
            quantity: 수량

        Returns:
            TradeCost 객체
        """
        trade_value = price * quantity

        return TradeCost(
            commission=trade_value * self.config.commission_rate,
            tax=trade_value * self.config.tax_rate,  # 매도 시에만 세금
            slippage=trade_value * self.config.slippage_rate
        )

    def get_effective_buy_price(self, price: float) -> float:
        """
        슬리피지 적용된 실효 매수가

        Args:
            price: 주문 가격

        Returns:
            슬리피지 적용된 가격 (높은 가격)
        """
        return price * (1 + self.config.slippage_rate)

    def get_effective_sell_price(self, price: float) -> float:
        """
        슬리피지 적용된 실효 매도가

        Args:
            price: 주문 가격

        Returns:
            슬리피지 적용된 가격 (낮은 가격)
        """
        return price * (1 - self.config.slippage_rate)

    def get_total_buy_cost_rate(self) -> float:
        """매수 시 총 비용률"""
        return self.config.commission_rate + self.config.slippage_rate

    def get_total_sell_cost_rate(self) -> float:
        """매도 시 총 비용률"""
        return self.config.commission_rate + self.config.tax_rate + self.config.slippage_rate

    def get_round_trip_cost_rate(self) -> float:
        """왕복 거래 비용률"""
        return self.get_total_buy_cost_rate() + self.get_total_sell_cost_rate()


if __name__ == "__main__":
    cost_model = CostModel()

    # 테스트
    price = 50000
    quantity = 100

    buy_cost = cost_model.calculate_buy_cost(price, quantity)
    sell_cost = cost_model.calculate_sell_cost(price, quantity)

    print(f"Trade value: {price * quantity:,}")
    print(f"\nBuy cost: {buy_cost.total:,.0f}")
    print(f"  - Commission: {buy_cost.commission:,.0f}")
    print(f"  - Slippage: {buy_cost.slippage:,.0f}")

    print(f"\nSell cost: {sell_cost.total:,.0f}")
    print(f"  - Commission: {sell_cost.commission:,.0f}")
    print(f"  - Tax: {sell_cost.tax:,.0f}")
    print(f"  - Slippage: {sell_cost.slippage:,.0f}")

    print(f"\nRound-trip cost rate: {cost_model.get_round_trip_cost_rate()*100:.3f}%")
