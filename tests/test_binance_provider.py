from trading_agent.config import settings
from trading_agent.exchange.binance import BinanceMarketData, get_market_data


def test_binance_is_the_default_crypto_provider():
    assert settings.exchange.name == "binance"
    assert isinstance(get_market_data(), BinanceMarketData)
