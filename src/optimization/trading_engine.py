"""
Inter-microgrid energy trading engine
Coordinates energy exchange between microgrids to optimize overall system efficiency
"""
import numpy as np
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from datetime import datetime
import logging

from src.config import MICROGRIDS, TRADING_FEE_PERCENT, MIN_TRADE_KWH

logger = logging.getLogger(__name__)


@dataclass
class TradeOffer:
    """Represents an energy trade offer"""
    microgrid_id: str
    offer_type: str  # 'sell' or 'buy'
    energy_kwh: float
    price_per_kwh: float
    timestamp: datetime
    expires_at: datetime
    priority: int = 0  # Higher = more urgent


@dataclass
class Trade:
    """Represents a completed trade"""
    id: str
    seller_id: str
    buyer_id: str
    energy_kwh: float
    price_per_kwh: float
    total_value: float
    fee: float
    timestamp: datetime
    status: str = 'completed'


class TradingEngine:
    """
    Manages energy trading between microgrids.
    
    Features:
    - Surplus/deficit matching
    - Price-based order matching
    - Fair allocation algorithms
    - Trading history and analytics
    """
    
    def __init__(self):
        self.active_offers: List[TradeOffer] = []
        self.completed_trades: List[Trade] = []
        self.trade_counter = 0
        self.fee_percent = TRADING_FEE_PERCENT
        self.min_trade = MIN_TRADE_KWH
    
    def get_microgrid_balance(
        self,
        microgrid_id: str,
        load_kw: float,
        solar_kw: float,
        wind_kw: float,
        battery_power_kw: float
    ) -> Dict:
        """
        Calculate energy balance for a microgrid.
        Positive balance = surplus (can sell)
        Negative balance = deficit (needs to buy)
        """
        generation = solar_kw + wind_kw
        net_load = load_kw - generation - battery_power_kw
        
        return {
            'microgrid_id': microgrid_id,
            'load_kw': load_kw,
            'generation_kw': generation,
            'battery_power_kw': battery_power_kw,
            'net_load_kw': net_load,
            'surplus_kw': max(0, -net_load),
            'deficit_kw': max(0, net_load),
            'status': 'surplus' if net_load < 0 else 'deficit' if net_load > 0 else 'balanced'
        }
    
    def create_offer(
        self,
        microgrid_id: str,
        offer_type: str,
        energy_kwh: float,
        price_per_kwh: float,
        duration_hours: float = 1.0
    ) -> TradeOffer:
        """Create a new trade offer"""
        now = datetime.utcnow()
        
        offer = TradeOffer(
            microgrid_id=microgrid_id,
            offer_type=offer_type,
            energy_kwh=abs(energy_kwh),
            price_per_kwh=price_per_kwh,
            timestamp=now,
            expires_at=datetime.utcnow()  # Would add duration
        )
        
        self.active_offers.append(offer)
        logger.info(f"Created {offer_type} offer: {energy_kwh} kWh @ ${price_per_kwh}/kWh")
        
        return offer
    
    def match_offers(self) -> List[Trade]:
        """
        Match buy and sell offers using price-time priority.
        Uses double auction mechanism.
        """
        # Separate and sort offers
        sells = sorted(
            [o for o in self.active_offers if o.offer_type == 'sell'],
            key=lambda x: x.price_per_kwh  # Lowest price first
        )
        buys = sorted(
            [o for o in self.active_offers if o.offer_type == 'buy'],
            key=lambda x: -x.price_per_kwh  # Highest price first
        )
        
        matched_trades = []
        matched_sell_ids = set()
        matched_buy_ids = set()
        
        for sell in sells:
            for buy in buys:
                # Skip if already matched
                if id(sell) in matched_sell_ids or id(buy) in matched_buy_ids:
                    continue
                
                # Skip self-trade
                if sell.microgrid_id == buy.microgrid_id:
                    continue
                
                # Check if prices cross (buyer willing to pay >= seller asking)
                if buy.price_per_kwh >= sell.price_per_kwh:
                    # Determine trade quantity and price
                    trade_qty = min(sell.energy_kwh, buy.energy_kwh)
                    
                    if trade_qty < self.min_trade:
                        continue
                    
                    # Midpoint pricing
                    trade_price = (sell.price_per_kwh + buy.price_per_kwh) / 2
                    
                    # Create trade
                    trade = self._execute_trade(
                        sell.microgrid_id,
                        buy.microgrid_id,
                        trade_qty,
                        trade_price
                    )
                    
                    matched_trades.append(trade)
                    
                    # Update remaining quantities
                    sell.energy_kwh -= trade_qty
                    buy.energy_kwh -= trade_qty
                    
                    if sell.energy_kwh < self.min_trade:
                        matched_sell_ids.add(id(sell))
                    if buy.energy_kwh < self.min_trade:
                        matched_buy_ids.add(id(buy))
        
        # Remove fully matched offers
        self.active_offers = [
            o for o in self.active_offers 
            if id(o) not in matched_sell_ids and id(o) not in matched_buy_ids
            and o.energy_kwh >= self.min_trade
        ]
        
        return matched_trades
    
    def _execute_trade(
        self,
        seller_id: str,
        buyer_id: str,
        energy_kwh: float,
        price_per_kwh: float
    ) -> Trade:
        """Execute a trade between two microgrids"""
        self.trade_counter += 1
        
        total_value = energy_kwh * price_per_kwh
        fee = total_value * self.fee_percent / 100
        
        trade = Trade(
            id=f"TRD-{self.trade_counter:06d}",
            seller_id=seller_id,
            buyer_id=buyer_id,
            energy_kwh=energy_kwh,
            price_per_kwh=price_per_kwh,
            total_value=total_value,
            fee=fee,
            timestamp=datetime.utcnow()
        )
        
        self.completed_trades.append(trade)
        
        logger.info(
            f"Trade executed: {seller_id} -> {buyer_id}: "
            f"{energy_kwh:.2f} kWh @ ${price_per_kwh:.2f}/kWh"
        )
        
        return trade
    
    def find_opportunities(
        self,
        microgrid_states: Dict[str, Dict]
    ) -> List[Dict]:
        """
        Identify trading opportunities across all microgrids.
        """
        opportunities = []
        
        # Find surplus and deficit microgrids
        surplus_mgs = [
            (mg_id, state) for mg_id, state in microgrid_states.items()
            if state.get('surplus_kw', 0) > self.min_trade
        ]
        
        deficit_mgs = [
            (mg_id, state) for mg_id, state in microgrid_states.items()
            if state.get('deficit_kw', 0) > self.min_trade
        ]
        
        # Generate opportunities
        for seller_id, seller_state in surplus_mgs:
            for buyer_id, buyer_state in deficit_mgs:
                tradeable = min(
                    seller_state['surplus_kw'],
                    buyer_state['deficit_kw']
                )
                
                if tradeable >= self.min_trade:
                    # Estimate fair price (average of grid prices)
                    seller_price = seller_state.get('energy_price', 5.0)
                    buyer_price = buyer_state.get('energy_price', 5.0)
                    fair_price = (seller_price + buyer_price) / 2
                    
                    # Calculate savings
                    savings_for_buyer = (buyer_price - fair_price) * tradeable
                    revenue_for_seller = fair_price * tradeable
                    
                    opportunities.append({
                        'seller_id': seller_id,
                        'buyer_id': buyer_id,
                        'energy_kwh': tradeable,
                        'suggested_price': fair_price,
                        'buyer_savings': savings_for_buyer,
                        'seller_revenue': revenue_for_seller,
                        'total_benefit': savings_for_buyer + revenue_for_seller * 0.1
                    })
        
        # Sort by total benefit
        opportunities.sort(key=lambda x: -x['total_benefit'])
        
        return opportunities
    
    def auto_trade(
        self,
        microgrid_states: Dict[str, Dict]
    ) -> List[Trade]:
        """
        Automatically execute optimal trades based on current states.
        """
        opportunities = self.find_opportunities(microgrid_states)
        executed_trades = []
        
        # Track remaining quantities
        remaining_surplus = {
            mg_id: state.get('surplus_kw', 0) 
            for mg_id, state in microgrid_states.items()
        }
        remaining_deficit = {
            mg_id: state.get('deficit_kw', 0)
            for mg_id, state in microgrid_states.items()
        }
        
        for opp in opportunities:
            seller = opp['seller_id']
            buyer = opp['buyer_id']
            
            # Check remaining capacity
            tradeable = min(
                remaining_surplus.get(seller, 0),
                remaining_deficit.get(buyer, 0),
                opp['energy_kwh']
            )
            
            if tradeable >= self.min_trade:
                trade = self._execute_trade(
                    seller, buyer, tradeable, opp['suggested_price']
                )
                executed_trades.append(trade)
                
                remaining_surplus[seller] -= tradeable
                remaining_deficit[buyer] -= tradeable
        
        return executed_trades
    
    def get_trading_summary(self, hours: int = 24) -> Dict:
        """Get summary of recent trading activity"""
        from datetime import timedelta
        
        cutoff = datetime.utcnow() - timedelta(hours=hours)
        recent_trades = [
            t for t in self.completed_trades 
            if t.timestamp > cutoff
        ]
        
        if not recent_trades:
            return {
                'period_hours': hours,
                'total_trades': 0,
                'total_energy_kwh': 0,
                'total_value': 0,
                'total_fees': 0,
                'average_price': 0
            }
        
        total_energy = sum(t.energy_kwh for t in recent_trades)
        total_value = sum(t.total_value for t in recent_trades)
        total_fees = sum(t.fee for t in recent_trades)
        
        # Per-microgrid stats
        mg_stats = {}
        for mg_id in MICROGRIDS.keys():
            sold = sum(t.energy_kwh for t in recent_trades if t.seller_id == mg_id)
            bought = sum(t.energy_kwh for t in recent_trades if t.buyer_id == mg_id)
            revenue = sum(t.total_value for t in recent_trades if t.seller_id == mg_id)
            spent = sum(t.total_value for t in recent_trades if t.buyer_id == mg_id)
            
            mg_stats[mg_id] = {
                'energy_sold_kwh': sold,
                'energy_bought_kwh': bought,
                'revenue': revenue,
                'spending': spent,
                'net_position': sold - bought,
                'net_value': revenue - spent
            }
        
        return {
            'period_hours': hours,
            'total_trades': len(recent_trades),
            'total_energy_kwh': total_energy,
            'total_value': total_value,
            'total_fees': total_fees,
            'average_price': total_value / total_energy if total_energy > 0 else 0,
            'microgrid_stats': mg_stats,
            'recent_trades': [
                {
                    'id': t.id,
                    'seller': t.seller_id,
                    'buyer': t.buyer_id,
                    'energy': t.energy_kwh,
                    'price': t.price_per_kwh,
                    'value': t.total_value,
                    'timestamp': t.timestamp.isoformat()
                }
                for t in recent_trades[-10:]  # Last 10 trades
            ]
        }
