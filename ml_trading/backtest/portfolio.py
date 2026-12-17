"""
포트폴리오 관리 - 포지션, 현금, 거래 이력
"""

import os
import sys
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from common_utils.log_config import set_logging
from ml_trading.config.settings import BacktestConfig, TradingConfig
from ml_trading.backtest.cost_model import CostModel

logger = set_logging('ml_trading')


@dataclass
class Position:
    """개별 포지션"""
    short_code: str
    quantity: int
    avg_price: float
    entry_date: datetime

    @property
    def market_value(self) -> float:
        """현재가 기준 시장가치 (현재가 필요시 외부에서 계산)"""
        return self.quantity * self.avg_price

    def cost_basis(self) -> float:
        """매입원가"""
        return self.quantity * self.avg_price


@dataclass
class Trade:
    """거래 기록"""
    trade_date: datetime
    short_code: str
    side: str  # BUY or SELL
    quantity: int
    price: float
    commission: float
    tax: float
    slippage: float
    realized_pnl: float = 0.0

    @property
    def total_cost(self) -> float:
        return self.commission + self.tax + self.slippage

    @property
    def net_amount(self) -> float:
        """실거래 금액 (비용 제외)"""
        amount = self.quantity * self.price
        if self.side == 'BUY':
            return -(amount + self.total_cost)
        else:
            return amount - self.total_cost


class Portfolio:
    """포트폴리오 관리 클래스"""

    def __init__(
            self,
            initial_capital: float = None,
            backtest_config: Optional[BacktestConfig] = None,
            trading_config: Optional[TradingConfig] = None
    ):
        self.backtest_config = backtest_config or BacktestConfig()
        self.trading_config = trading_config or TradingConfig()
        self.cost_model = CostModel(self.backtest_config)

        self.initial_capital = initial_capital or self.backtest_config.initial_capital
        self.cash = self.initial_capital
        self.positions: Dict[str, Position] = {}
        self.trades: List[Trade] = []
        self.equity_curve: List[Dict] = []

    def get_position(self, short_code: str) -> Optional[Position]:
        """포지션 조회"""
        return self.positions.get(short_code)

    def get_position_value(self, short_code: str, current_price: float) -> float:
        """포지션 시장가치"""
        position = self.get_position(short_code)
        if position:
            return position.quantity * current_price
        return 0.0

    def get_total_position_value(self, current_prices: Dict[str, float]) -> float:
        """전체 포지션 시장가치"""
        total = 0.0
        for code, position in self.positions.items():
            price = current_prices.get(code, position.avg_price)
            total += position.quantity * price
        return total

    def get_total_equity(self, current_prices: Dict[str, float]) -> float:
        """총 자산 (현금 + 포지션)"""
        return self.cash + self.get_total_position_value(current_prices)

    def get_position_ratio(self, current_prices: Dict[str, float]) -> float:
        """투자 비중"""
        equity = self.get_total_equity(current_prices)
        if equity == 0:
            return 0.0
        return self.get_total_position_value(current_prices) / equity

    def can_buy(
            self,
            short_code: str,
            price: float,
            quantity: int,
            current_prices: Dict[str, float]
    ) -> bool:
        """매수 가능 여부 확인"""
        cost = self.cost_model.calculate_buy_cost(price, quantity)
        total_cost = price * quantity + cost.total

        # 현금 부족
        if total_cost > self.cash:
            return False

        # 최소 거래금액
        if price * quantity < self.trading_config.min_trade_amount:
            return False

        # 종목당 최대 비중 체크
        equity = self.get_total_equity(current_prices)
        current_position_value = self.get_position_value(short_code, price)
        new_position_value = current_position_value + price * quantity

        if new_position_value / equity > self.trading_config.max_position_per_stock:
            return False

        # 총 투자 비중 체크
        new_total_position = self.get_total_position_value(current_prices) + price * quantity
        if new_total_position / equity > self.trading_config.max_total_position:
            return False

        return True

    def buy(
            self,
            trade_date: datetime,
            short_code: str,
            price: float,
            quantity: int
    ) -> Optional[Trade]:
        """
        매수 실행

        Returns:
            Trade 객체 또는 None (매수 실패 시)
        """
        cost = self.cost_model.calculate_buy_cost(price, quantity)
        effective_price = self.cost_model.get_effective_buy_price(price)
        total_cost = effective_price * quantity + cost.commission

        if total_cost > self.cash:
            logger.warning(f"Insufficient cash for buy: {short_code}")
            return None

        # 현금 차감
        self.cash -= total_cost

        # 포지션 업데이트
        if short_code in self.positions:
            pos = self.positions[short_code]
            total_quantity = pos.quantity + quantity
            total_value = pos.avg_price * pos.quantity + effective_price * quantity
            pos.avg_price = total_value / total_quantity
            pos.quantity = total_quantity
        else:
            self.positions[short_code] = Position(
                short_code=short_code,
                quantity=quantity,
                avg_price=effective_price,
                entry_date=trade_date
            )

        # 거래 기록
        trade = Trade(
            trade_date=trade_date,
            short_code=short_code,
            side='BUY',
            quantity=quantity,
            price=effective_price,
            commission=cost.commission,
            tax=cost.tax,
            slippage=cost.slippage
        )
        self.trades.append(trade)

        logger.debug(f"BUY {short_code}: {quantity} @ {effective_price:,.0f}")
        return trade

    def sell(
            self,
            trade_date: datetime,
            short_code: str,
            price: float,
            quantity: int = None
    ) -> Optional[Trade]:
        """
        매도 실행

        Args:
            trade_date: 거래일
            short_code: 종목코드
            price: 주문가격
            quantity: 수량 (None이면 전량 매도)

        Returns:
            Trade 객체 또는 None (매도 실패 시)
        """
        if short_code not in self.positions:
            logger.warning(f"No position to sell: {short_code}")
            return None

        pos = self.positions[short_code]

        if quantity is None:
            quantity = pos.quantity
        elif quantity > pos.quantity:
            quantity = pos.quantity

        cost = self.cost_model.calculate_sell_cost(price, quantity)
        effective_price = self.cost_model.get_effective_sell_price(price)

        # 실현 손익 계산
        realized_pnl = (effective_price - pos.avg_price) * quantity - cost.total

        # 현금 추가
        self.cash += effective_price * quantity - cost.commission - cost.tax

        # 포지션 업데이트
        pos.quantity -= quantity
        if pos.quantity == 0:
            del self.positions[short_code]

        # 거래 기록
        trade = Trade(
            trade_date=trade_date,
            short_code=short_code,
            side='SELL',
            quantity=quantity,
            price=effective_price,
            commission=cost.commission,
            tax=cost.tax,
            slippage=cost.slippage,
            realized_pnl=realized_pnl
        )
        self.trades.append(trade)

        logger.debug(f"SELL {short_code}: {quantity} @ {effective_price:,.0f}, PnL: {realized_pnl:,.0f}")
        return trade

    def record_equity(self, date: datetime, current_prices: Dict[str, float]) -> None:
        """자산 기록"""
        equity = self.get_total_equity(current_prices)
        position_value = self.get_total_position_value(current_prices)

        self.equity_curve.append({
            'date': date,
            'equity': equity,
            'cash': self.cash,
            'position_value': position_value,
            'position_count': len(self.positions)
        })

    def get_equity_df(self) -> pd.DataFrame:
        """자산 기록 DataFrame"""
        return pd.DataFrame(self.equity_curve)

    def get_trades_df(self) -> pd.DataFrame:
        """거래 기록 DataFrame"""
        if not self.trades:
            return pd.DataFrame()

        return pd.DataFrame([
            {
                'trade_date': t.trade_date,
                'short_code': t.short_code,
                'side': t.side,
                'quantity': t.quantity,
                'price': t.price,
                'commission': t.commission,
                'tax': t.tax,
                'slippage': t.slippage,
                'realized_pnl': t.realized_pnl,
                'net_amount': t.net_amount
            }
            for t in self.trades
        ])

    def get_summary(self, current_prices: Dict[str, float]) -> Dict:
        """포트폴리오 요약"""
        equity = self.get_total_equity(current_prices)
        total_pnl = equity - self.initial_capital
        total_return = (equity / self.initial_capital - 1) * 100

        trades_df = self.get_trades_df()
        total_commission = trades_df['commission'].sum() if len(trades_df) > 0 else 0
        total_tax = trades_df['tax'].sum() if len(trades_df) > 0 else 0

        return {
            'initial_capital': self.initial_capital,
            'final_equity': equity,
            'total_pnl': total_pnl,
            'total_return_pct': total_return,
            'cash': self.cash,
            'position_value': self.get_total_position_value(current_prices),
            'position_count': len(self.positions),
            'trade_count': len(self.trades),
            'total_commission': total_commission,
            'total_tax': total_tax
        }


if __name__ == "__main__":
    from datetime import datetime

    # 테스트
    portfolio = Portfolio(initial_capital=10_000_000)

    current_prices = {'005930': 70000, '000660': 150000}

    # 매수
    portfolio.buy(datetime.now(), '005930', 70000, 50)
    portfolio.buy(datetime.now(), '000660', 150000, 20)

    # 자산 기록
    portfolio.record_equity(datetime.now(), current_prices)

    # 요약
    summary = portfolio.get_summary(current_prices)
    print("\nPortfolio Summary:")
    for key, value in summary.items():
        if isinstance(value, float):
            print(f"  {key}: {value:,.2f}")
        else:
            print(f"  {key}: {value}")

    # 매도
    portfolio.sell(datetime.now(), '005930', 72000, 30)

    current_prices['005930'] = 72000
    summary = portfolio.get_summary(current_prices)
    print("\nAfter partial sell:")
    print(f"  Cash: {summary['cash']:,.0f}")
    print(f"  Total PnL: {summary['total_pnl']:,.0f}")
