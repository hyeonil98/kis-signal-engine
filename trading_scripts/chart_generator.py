import os
import pandas as pd
import mplfinance as mpf
import matplotlib.pyplot as plt
from datetime import datetime, timedelta
import numpy as np

from db_utils.db_info import SELECT_STOCK_DAILY_PRICE
from db_utils.db_manager import engine


class StockChartGenerator:
    def __init__(self, db_config):
        self.db_config = db_config
        self.engine = engine

    def fetch_stock_data(self, short_code, days=60):
        """MySQL에서 주가 데이터 조회"""
        try:
            with self.engine.begin() as conn:
                df = pd.read_sql(SELECT_STOCK_DAILY_PRICE, conn, params=(short_code, ))

            conn.close()

            if df.empty:
                raise ValueError(f"종목코드 '{short_code}'에 대한 데이터가 없습니다.")

            df['date'] = pd.to_datetime(df['date'])
            df.set_index('date', inplace=True)

            # 최근 N일 데이터만 필터링
            if days and len(df) > days:
                df = df.tail(days)

            return df
        except Exception as e:
            print(f"데이터 조회 중 오류 발생: {e}")
            raise

    def add_technical_indicators(self, df):
        """기술적 지표 추가"""
        # 이동평균선
        df['MA5'] = df['close'].rolling(window=5).mean()
        df['MA20'] = df['close'].rolling(window=20).mean()
        df['MA60'] = df['close'].rolling(window=60).mean()

        # RSI
        delta = df['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        df['RSI'] = 100 - (100 / (1 + rs))

        # MACD
        exp1 = df['close'].ewm(span=12, adjust=False).mean()
        exp2 = df['close'].ewm(span=26, adjust=False).mean()
        df['MACD'] = exp1 - exp2
        df['Signal'] = df['MACD'].ewm(span=9, adjust=False).mean()

        # 볼린저 밴드
        df['BB_Middle'] = df['close'].rolling(window=20).mean()
        std = df['close'].rolling(window=20).std()
        df['BB_Upper'] = df['BB_Middle'] + (std * 2)
        df['BB_Lower'] = df['BB_Middle'] - (std * 2)

        return df

    def generate_chart(self, ticker, output_path, style='korean'):
        """차트 이미지 생성"""
        try:
            df = self.fetch_stock_data(ticker)
            df = self.add_technical_indicators(df)
        except Exception as e:
            print(f"차트 생성 실패: {e}")
            raise

        # 한글 폰트 설정
        if style == 'korean':
            plt.rcParams['font.family'] = 'Malgun Gothic'
            plt.rcParams['axes.unicode_minus'] = False

        # mplfinance 스타일 커스터마이징
        mc = mpf.make_marketcolors(
            up='red', down='blue',  # 한국식 색상
            edge='inherit',
            wick='inherit',
            volume='in'
        )

        s = mpf.make_mpf_style(
            marketcolors=mc,
            gridstyle='-',
            y_on_right=False
        )

        # 추가 플롯 설정
        apds = [
            mpf.make_addplot(df['MA5'], color='purple', width=1),
            mpf.make_addplot(df['MA20'], color='orange', width=1),
            mpf.make_addplot(df['MA60'], color='green', width=1),
            mpf.make_addplot(df['BB_Upper'], color='gray', linestyle='--', width=0.7),
            mpf.make_addplot(df['BB_Lower'], color='gray', linestyle='--', width=0.7),
        ]

        # 차트 생성
        mpf.plot(
            df,
            type='candle',
            style=s,
            addplot=apds,
            volume=True,
            title=f'{ticker} Stock Chart',
            figsize=(12, 8),
            savefig=output_path
        )

        return output_path

    def generate_multi_timeframe_chart(self, ticker, output_path):
        """다중 타임프레임 차트 (1개월, 3개월, 6개월)"""
        fig, axes = plt.subplots(3, 1, figsize=(14, 12))
        plt.rcParams['font.family'] = 'Malgun Gothic'
        plt.rcParams['axes.unicode_minus'] = False
        timeframes = [
            (30, '1개월'),
            (90, '3개월'),
            (180, '6개월')
        ]

        for idx, (days, label) in enumerate(timeframes):
            try:
                df = self.fetch_stock_data(ticker, days)
                df = self.add_technical_indicators(df)
            except Exception as e:
                print(f"{label} 차트 생성 실패: {e}")
                continue

            ax = axes[idx]

            # 캔들스틱 차트
            for i in range(len(df)):
                date = df.index[i]
                open_price = df.iloc[i]['open']
                close_price = df.iloc[i]['close']
                high_price = df.iloc[i]['high']
                low_price = df.iloc[i]['low']

                color = 'red' if close_price >= open_price else 'blue'

                # 몸통
                ax.plot([i, i], [open_price, close_price],
                        color=color, linewidth=3, solid_capstyle='round')
                # 그림자
                ax.plot([i, i], [low_price, high_price],
                        color=color, linewidth=0.5)

            # 이동평균선
            ax.plot(df['MA5'].values, label='MA5', linewidth=1)
            ax.plot(df['MA20'].values, label='MA20', linewidth=1)

            ax.set_title(f'{ticker} - {label}')
            ax.legend()
            ax.grid(True, alpha=0.3)

        plt.tight_layout()

        plt.savefig(output_path, dpi=150)
        plt.close()

        return output_path


# 사용 예시
generator = StockChartGenerator({
    'host': 'localhost',
    'user': 'your_user',
    'password': 'your_password',
    'database': 'stock_db'
})

# 스크립트가 있는 디렉토리에 charts 폴더 생성
script_dir = os.path.dirname(os.path.abspath(__file__))
charts_dir = os.path.join(script_dir, 'charts')
os.makedirs(charts_dir, exist_ok=True)

# 차트 저장 경로
output_path = os.path.join(charts_dir, 'samsung_chart.png')
print(f"차트 저장 위치: {output_path}")

generator.generate_multi_timeframe_chart('000440', output_path)