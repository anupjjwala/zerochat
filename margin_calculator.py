#!/usr/bin/env python3
"""
NSE F&O Margin Calculator
Integrates the marginism library with NSE SPAN file downloading to compute
SPAN margin, exposure margin, total margin, and hedging benefits for
F&O strategies — entirely offline after the SPAN file is fetched.

Usage:
    python margin_calculator.py
"""

import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

from span_downloader import SPANDownloader

logging.basicConfig(level=logging.WARNING, format="%(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

try:
    from marginism import RiskEngine
    _MARGINISM_OK = True
except ImportError:
    _MARGINISM_OK = False


def _require_marginism():
    if not _MARGINISM_OK:
        print("\nERROR: marginism is not installed.")
        print("Install it with:  pip install marginism\n")
        return False
    return True


# ---------------------------------------------------------------------------
# MarginCalculator
# ---------------------------------------------------------------------------

class MarginCalculator:
    """High-level wrapper around marginism.RiskEngine with SPAN file management."""

    def __init__(self, spn_path: Optional[str] = None, download_dir: str = "span_files"):
        self.downloader = SPANDownloader(download_dir)
        self.engine: Optional[Any] = None
        self.spn_path: Optional[Path] = None

        if spn_path:
            self.load(spn_path)

    # ------------------------------------------------------------------
    # SPAN file management
    # ------------------------------------------------------------------

    def load(self, spn_path: str) -> bool:
        """Load a local .spn file into the risk engine."""
        if not _require_marginism():
            return False
        p = Path(spn_path)
        if not p.exists():
            print(f"SPAN file not found: {spn_path}")
            return False
        try:
            self.engine = RiskEngine.from_file(str(p))
            self.spn_path = p
            print(f"Loaded SPAN file: {p.name}")
            return True
        except Exception as exc:
            print(f"Failed to load SPAN file: {exc}")
            return False

    def load_latest(self) -> bool:
        """Download (if needed) and load the most recent SPAN file."""
        if not _require_marginism():
            return False
        print("Fetching latest SPAN file from NSE Clearing…")
        spn = self.downloader.download_with_fallback()
        if not spn:
            print(
                "Could not download SPAN file.\n"
                "Check your internet connection or download manually from:\n"
                "  https://www.nseclearing.in/risk-management/equity-derivatives/nsccl-span\n"
                "Then use: calculator.load('<path/to/nsccl.YYYYMMDD.s.spn>')"
            )
            return False
        return self.load(str(spn))

    # ------------------------------------------------------------------
    # Order helpers
    # ------------------------------------------------------------------

    @staticmethod
    def buy(tradingsymbol: str, quantity: int, exchange: str = "NFO") -> Dict:
        return {
            "exchange": exchange,
            "tradingsymbol": tradingsymbol,
            "transaction_type": "BUY",
            "quantity": quantity,
        }

    @staticmethod
    def sell(tradingsymbol: str, quantity: int, exchange: str = "NFO") -> Dict:
        return {
            "exchange": exchange,
            "tradingsymbol": tradingsymbol,
            "transaction_type": "SELL",
            "quantity": quantity,
        }

    # ------------------------------------------------------------------
    # Calculation
    # ------------------------------------------------------------------

    def calculate(self, orders: List[Dict]) -> Optional[Dict]:
        """Run margin calculation for a basket of orders."""
        if not self.engine:
            print("No SPAN file loaded. Call load() or load_latest() first.")
            return None
        try:
            return self.engine.basket(orders)
        except Exception as exc:
            print(f"Calculation error: {exc}")
            return None

    # ------------------------------------------------------------------
    # Display
    # ------------------------------------------------------------------

    def show(self, title: str, orders: List[Dict]):
        """Calculate and print a formatted margin table for *orders*."""
        result = self.calculate(orders)
        if result is None:
            return
        self._print_result(title, result)

    @staticmethod
    def _print_result(title: str, result: Dict):
        data = result.get("data", {})
        legs: List[Dict] = data.get("legs", [])
        final: Dict = data.get("final", {})

        print(f"\n{'='*68}")
        print(f"  {title}")
        print(f"{'='*68}")
        print(f"  {'Instrument':<36} {'SPAN':>10} {'Exposure':>10} {'Premium':>10}")
        print(f"  {'-'*36} {'-'*10} {'-'*10} {'-'*10}")

        for leg in legs:
            sym = leg.get("tradingsymbol", "")[:36]
            span = leg.get("span", 0)
            exp = leg.get("exposure", 0)
            prem = leg.get("option_premium", 0)
            print(f"  {sym:<36} {span:>10,.0f} {exp:>10,.0f} {prem:>10,.0f}")

        span_total = final.get("span", 0)
        exp_total = final.get("exposure", 0)
        margin_total = final.get("total", 0)
        print(f"  {'─'*68}")
        print(f"  {'TOTAL':<36} {span_total:>10,.0f} {exp_total:>10,.0f}")
        print(f"\n  Total Margin Required : ₹ {margin_total:>12,.2f}")

        benefit = final.get("total_with_benefit", margin_total)
        savings = margin_total - benefit
        if savings > 1:
            print(f"  Margin with Benefit   : ₹ {benefit:>12,.2f}")
            print(f"  Margin Savings        : ₹ {savings:>12,.2f}")

        print()


# ---------------------------------------------------------------------------
# Pre-built strategy demos
# ---------------------------------------------------------------------------

def run_strategy_demos(calc: MarginCalculator, lot_size: int = 75, symbol_prefix: str = "NIFTY"):
    """Run 8 illustrative strategies. Adjust *lot_size* and *symbol_prefix*
    to match the symbols present in your loaded SPAN file."""

    print("\n" + "=" * 68)
    print("  SPAN Margin Demos — edit symbol names to match your SPAN file")
    print("=" * 68)

    # These trading symbols must exist in your loaded .spn file.
    # Edit to match the expiry / strikes present in your downloaded SPAN file.
    FUT   = f"{symbol_prefix}JUNFUT"
    CE_ATM = f"{symbol_prefix}JUN23700CE"
    PE_ATM = f"{symbol_prefix}JUN23700PE"
    CE_OTM = f"{symbol_prefix}JUN23800CE"
    PE_OTM = f"{symbol_prefix}JUN23600PE"
    FUT_FAR = f"{symbol_prefix}JULFUT"

    B = calc.buy
    S = calc.sell

    strategies = [
        ("1. Long Futures",
         [B(FUT, lot_size)]),
        ("2. Naked Short Call",
         [S(CE_ATM, lot_size)]),
        ("3. Short Straddle  (sell ATM call + put)",
         [S(CE_ATM, lot_size), S(PE_ATM, lot_size)]),
        ("4. Short Strangle  (sell OTM call + put)",
         [S(CE_OTM, lot_size), S(PE_OTM, lot_size)]),
        ("5. Covered Call    (long futures + short call)",
         [B(FUT, lot_size), S(CE_ATM, lot_size)]),
        ("6. Protective Put  (long futures + long put)",
         [B(FUT, lot_size), B(PE_ATM, lot_size)]),
        ("7. Calendar Spread (near futures vs far futures)",
         [B(FUT, lot_size), S(FUT_FAR, lot_size)]),
        ("8. Iron Condor     (4-leg, sell inner + buy outer)",
         [S(CE_ATM, lot_size), B(CE_OTM, lot_size),
          S(PE_ATM, lot_size), B(PE_OTM, lot_size)]),
    ]

    for title, orders in strategies:
        calc.show(title, orders)


# ---------------------------------------------------------------------------
# Interactive CLI
# ---------------------------------------------------------------------------

def _input_orders() -> List[Dict]:
    """Prompt the user to enter orders interactively."""
    orders = []
    print("\nEnter orders (blank tradingsymbol to stop):")
    while True:
        sym = input("  Trading symbol (e.g. NIFTY26JUN23700CE): ").strip()
        if not sym:
            break
        txn = input("  Transaction type [BUY/SELL]: ").strip().upper()
        if txn not in ("BUY", "SELL"):
            print("  Must be BUY or SELL — skipping.")
            continue
        qty_str = input("  Quantity (units, e.g. 75 for 1 NIFTY lot): ").strip()
        try:
            qty = int(qty_str)
        except ValueError:
            print("  Invalid quantity — skipping.")
            continue
        exch = input("  Exchange [NFO]: ").strip() or "NFO"
        orders.append({
            "exchange": exch,
            "tradingsymbol": sym,
            "transaction_type": txn,
            "quantity": qty,
        })
        print(f"  Added: {txn} {qty} × {sym} on {exch}")
    return orders


def main():
    print("=" * 60)
    print("  NSE F&O Margin Calculator  (powered by marginism)")
    print("=" * 60)

    if not _require_marginism():
        return

    calc = MarginCalculator()

    while True:
        spn_loaded = calc.engine is not None
        spn_label = f"[{calc.spn_path.name}]" if spn_loaded else "[no file loaded]"

        print(f"\nSPAN file: {spn_label}")
        print("─" * 50)
        print("1. Download & load latest SPAN file from NSE")
        print("2. Load a local .spn file")
        print("3. Show demo strategy margins" + ("" if spn_loaded else "  (load SPAN first)"))
        print("4. Calculate custom position margin" + ("" if spn_loaded else "  (load SPAN first)"))
        print("5. List locally cached SPAN files")
        print("6. Exit")
        print("─" * 50)

        choice = input("Choice (1-6): ").strip()

        if choice == "1":
            calc.load_latest()

        elif choice == "2":
            path = input("Path to .spn file: ").strip()
            calc.load(path)

        elif choice == "3":
            if not spn_loaded:
                print("Load a SPAN file first (options 1 or 2).")
            else:
                lot_size_str = input("Lot size (default 75): ").strip()
                lot_size = int(lot_size_str) if lot_size_str.isdigit() else 75
                prefix = input("Symbol prefix (default NIFTY): ").strip() or "NIFTY"
                run_strategy_demos(calc, lot_size=lot_size, symbol_prefix=prefix)

        elif choice == "4":
            if not spn_loaded:
                print("Load a SPAN file first (options 1 or 2).")
            else:
                orders = _input_orders()
                if orders:
                    calc.show("Custom Position", orders)
                else:
                    print("No orders entered.")

        elif choice == "5":
            files = calc.downloader.list_local_files()
            if files:
                print(f"\nCached SPAN files ({len(files)}):")
                for f in files:
                    size_mb = f.stat().st_size / 1_048_576
                    print(f"  {f.name}  ({size_mb:.1f} MB)")
            else:
                print("No locally cached SPAN files.")

        elif choice == "6":
            print("Goodbye.")
            break

        else:
            print("Invalid choice.")


if __name__ == "__main__":
    main()
