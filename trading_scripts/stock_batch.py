import os
import sys

current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.abspath(os.path.join(current_dir, ".."))
sys.path.append(parent_dir)

from trading_scripts.kosdaq_code import KosdaqCollector
from trading_scripts.kospi_code import KospiCollector
from trading_scripts.stock_func import BatchMonitor


def start_batch_monitor():
    # kospi_monitor = KospiCollector()
    # kospi_monitor._progress()
    #
    # kosdaq_monitor = KosdaqCollector()
    # kosdaq_monitor._progress()

    batch_monitor = BatchMonitor()
    batch_monitor._progress()

if __name__ == '__main__':
    start_batch_monitor()