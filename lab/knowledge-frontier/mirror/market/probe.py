import urllib.request, json
U = {
 "coingecko":"https://api.coingecko.com/api/v3/ping",
 "binance":"https://api.binance.com/api/v3/ticker/24hr?symbol=BTCUSDT",
 "kraken":"https://api.kraken.com/0/public/Time",
 "yahoo":"https://query1.finance.yahoo.com/v8/finance/chart/SPY?range=5d&interval=1d",
 "stooq":"https://stooq.com/q/d/l/?s=spy.us&i=d",
 "fred":"https://fred.stlouisfed.org/graph/fredgraph.csv?id=VIXCLS",
 "gdelt":"https://api.gdeltproject.org/api/v2/doc/doc?query=market&mode=artlist&format=json&maxrecords=2",
 "ecb":"https://data-api.ecb.europa.eu/service/data/EXR/D.USD.EUR.SP00.A?lastNObservations=2&format=csvdata",
 "worldbank":"https://api.worldbank.org/v2/country/all/indicator/NY.GDP.MKTP.CD?format=json&per_page=1",
 "feargreed":"https://api.alternative.me/fng/?limit=2",
 "hackernews":"https://hacker-news.firebaseio.com/v0/topstories.json",
 "reddit":"https://www.reddit.com/r/wallstreetbets/top.json?limit=2",
 "frankfurter":"https://api.frankfurter.app/latest",
 "wikipedia":"https://en.wikipedia.org/api/rest_v1/page/summary/Stock_market",
 "bybit":"https://api.bybit.com/v5/market/tickers?category=spot&symbol=BTCUSDT",
 "okx":"https://www.okx.com/api/v5/market/ticker?instId=BTC-USDT",
 "pypi":"https://pypi.org/simple/yfinance/",
}
for k,u in U.items():
    try:
        r=urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0"}),timeout=15)
        print("NET",k,r.status,len(r.read()),flush=True)
    except Exception as e:
        print("NET",k,"ERR",str(e)[:80],flush=True)
print('SUMMARY_JSON: {"probe":"done"}')
