from trading_agent.exchange.alpaca_paper import AlpacaPaperBroker

class Response:
    def __init__(self, data): self.data=data; self.content=b"1"
    def raise_for_status(self): pass
    def json(self): return self.data

class Session:
    def __init__(self): self.calls=[]
    def request(self, method, url, **kwargs):
        self.calls.append((method,url,kwargs))
        if url.endswith("/v2/account"):
            return Response({"status":"ACTIVE","account_blocked":False,"trading_blocked":False,"crypto_status":"ACTIVE","cash":"100000","equity":"100000"})
        if url.endswith("/v2/positions"): return Response([])
        return Response({"id":"paper-order-id","status":"new"})

def test_adapter_uses_paper_host_and_reads_account():
    session=Session(); broker=AlpacaPaperBroker("key","secret",session=session)
    assert broker.equity({}) == 100000
    assert all("paper-api.alpaca.markets" in call[1] for call in session.calls)

def test_adapter_rejects_live_host_override_and_unsupported_assets():
    assert AlpacaPaperBroker.BASE_URL == "https://paper-api.alpaca.markets"
    try: AlpacaPaperBroker._api_symbol("EURUSD")
    except ValueError: pass
    else: raise AssertionError("unsupported symbol was accepted")

def test_adapter_is_long_only():
    broker=object.__new__(AlpacaPaperBroker)
    result=broker.market_short("BTCUSDT", 100, 50000)
    assert not result.ok and result.status == "rejected"
