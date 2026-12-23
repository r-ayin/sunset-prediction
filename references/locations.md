# Built-in City Coordinates & Photography Spots / 内置城市坐标与机位

> In v3.0.0, the authoritative city database lives in [`src/sunset_prediction/locations.py`](../src/sunset_prediction/locations.py) (40 China destinations + 25 global cities).
> Any city not listed below is resolved dynamically via the free [Open-Meteo Geocoding API](https://open-meteo.com/en/docs/geocoding-api), favoring highest-population cities over homonymous towns. Timezones are fetched dynamically (`timezone=auto`).

## China Destinations (40 Built-in)

| City (ZH) | City (EN) | Latitude | Longitude | Timezone |
|-----------|-----------|----------|-----------|----------|
| 杭州 | Hangzhou | 30.2741 | 120.1551 | Asia/Shanghai |
| 北京 | Beijing | 39.9042 | 116.4074 | Asia/Shanghai |
| 上海 | Shanghai | 31.2304 | 121.4737 | Asia/Shanghai |
| 深圳 | Shenzhen | 22.5431 | 114.0579 | Asia/Shanghai |
| 广州 | Guangzhou | 23.1291 | 113.2644 | Asia/Shanghai |
| 成都 | Chengdu | 30.5728 | 104.0668 | Asia/Shanghai |
| 南京 | Nanjing | 32.0603 | 118.7969 | Asia/Shanghai |
| 苏州 | Suzhou | 31.2990 | 120.5853 | Asia/Shanghai |
| 武汉 | Wuhan | 30.5928 | 114.3055 | Asia/Shanghai |
| 长沙 | Changsha | 28.2282 | 112.9388 | Asia/Shanghai |
| 重庆 | Chongqing | 29.4316 | 106.9123 | Asia/Shanghai |
| 西安 | Xi'an | 34.3416 | 108.9398 | Asia/Shanghai |
| 厦门 | Xiamen | 24.4798 | 118.0894 | Asia/Shanghai |
| 青岛 | Qingdao | 36.0671 | 120.3826 | Asia/Shanghai |
| 大连 | Dalian | 38.9140 | 121.6147 | Asia/Shanghai |
| 昆明 | Kunming | 25.0389 | 102.7183 | Asia/Shanghai |
| 拉萨 | Lhasa | 29.6500 | 91.1000 | Asia/Shanghai |
| 丽江 | Lijiang | 26.8721 | 100.2299 | Asia/Shanghai |
| 大理 | Dali | 25.6065 | 100.2676 | Asia/Shanghai |
| 三亚 | Sanya | 18.2528 | 109.5120 | Asia/Shanghai |
| 香港 | Hong Kong | 22.3193 | 114.1694 | Asia/Hong_Kong |
| 台北 | Taipei | 25.0330 | 121.5654 | Asia/Taipei |
| 澳门 | Macau | 22.1987 | 113.5439 | Asia/Macau |
| 乌鲁木齐 | Urumqi | 43.8256 | 87.6168 | Asia/Urumqi |
| 哈尔滨 | Harbin | 45.8038 | 126.5350 | Asia/Shanghai |
| 桂林 | Guilin | 25.2740 | 110.2993 | Asia/Shanghai |
| 黄山 | Huangshan | 30.1319 | 118.1707 | Asia/Shanghai |
| 香格里拉 | Shangri-La | 27.8268 | 99.7070 | Asia/Shanghai |
| 稻城 | Daocheng | 29.0375 | 100.2981 | Asia/Shanghai |
| 敦煌 | Dunhuang | 40.1421 | 94.6619 | Asia/Shanghai |
| 西宁 | Xining | 36.6171 | 101.7782 | Asia/Shanghai |
| 青海湖 | Qinghai Lake | 36.8900 | 100.2000 | Asia/Shanghai |
| 沈阳 | Shenyang | 41.8057 | 123.4315 | Asia/Shanghai |
| 天津 | Tianjin | 39.3434 | 117.3616 | Asia/Shanghai |
| 郑州 | Zhengzhou | 34.7466 | 113.6253 | Asia/Shanghai |
| 合肥 | Hefei | 31.8206 | 117.2272 | Asia/Shanghai |
| 福州 | Fuzhou | 26.0745 | 119.2965 | Asia/Shanghai |
| 海口 | Haikou | 20.0440 | 110.1999 | Asia/Shanghai |
| 宁波 | Ningbo | 29.8683 | 121.5440 | Asia/Shanghai |
| 珠海 | Zhuhai | 22.2710 | 113.5767 | Asia/Shanghai |

*(40 destinations total across mainland China, Hong Kong, Taipei, and Macau.)*

## Global Cities (25 Built-in)

| City (EN) | City (ZH) | Latitude | Longitude | Timezone |
|-----------|-----------|----------|-----------|----------|
| Tokyo | 东京 | 35.6762 | 139.6503 | Asia/Tokyo |
| Kyoto | 京都 | 35.0116 | 135.7681 | Asia/Tokyo |
| Osaka | 大阪 | 34.6937 | 135.5023 | Asia/Tokyo |
| Seoul | 首尔 | 37.5665 | 126.9780 | Asia/Seoul |
| Bangkok | 曼谷 | 13.7563 | 100.5018 | Asia/Bangkok |
| Chiang Mai | 清迈 | 18.7883 | 98.9853 | Asia/Bangkok |
| Singapore | 新加坡 | 1.3521 | 103.8198 | Asia/Singapore |
| Bali | 巴厘岛 | -8.6705 | 115.2126 | Asia/Makassar |
| Dubai | 迪拜 | 25.2048 | 55.2708 | Asia/Dubai |
| Cairo | 开罗 | 30.0444 | 31.2357 | Africa/Cairo |
| New York | 纽约 | 40.7128 | -74.0060 | America/New_York |
| San Francisco | 旧金山 | 37.7749 | -122.4194 | America/Los_Angeles |
| Los Angeles | 洛杉矶 | 34.0522 | -118.2437 | America/Los_Angeles |
| Seattle | 西雅图 | 47.6062 | -122.3321 | America/Los_Angeles |
| Vancouver | 温哥华 | 49.2827 | -123.1207 | America/Vancouver |
| Toronto | 多伦多 | 43.6532 | -79.3832 | America/Toronto |
| London | 伦敦 | 51.5074 | -0.1278 | Europe/London |
| Paris | 巴黎 | 48.8566 | 2.3522 | Europe/Paris |
| Rome | 罗马 | 41.9028 | 12.4964 | Europe/Rome |
| Barcelona | 巴塞罗那 | 41.3874 | 2.1686 | Europe/Madrid |
| Zurich | 苏黎世 | 47.3769 | 8.5417 | Europe/Zurich |
| Reykjavik | 雷克雅未克 | 64.1466 | -21.9426 | Atlantic/Reykjavik |
| Sydney | 悉尼 | -33.8688 | 151.2093 | Australia/Sydney |
| Melbourne | 墨尔本 | -37.8136 | 144.9631 | Australia/Melbourne |
| Queenstown | 皇后镇 | -45.0312 | 168.6626 | Pacific/Auckland |

## 杭州摄影点位（Curated Hangzhou Spots）

| 点位 | Spot (EN) | 特点 / Notes |
|------|-----------|--------------|
| 西湖·断桥 | Broken Bridge, West Lake | 经典机位，日落方向正对宝石山 |
| 宝石山·蛤蟆峰 | Hama Peak, Baoshi Hill | 俯拍西湖全景+保俶塔，需提前 1h 爬山 |
| 龙井·茶园 | Longjing Tea Terraces | 茶山+晚霞，层次感强，春秋季最佳 |
| 钱塘江边 | Qiantang Riverfront | 开阔江面倒影 |
| 小河直街 | Xiaohe Historic Street | 运河+老街+晚霞，蓝调时刻最佳 |
| 馒头山 | Mantou Mountain | 老杭州生活气息 |
| 良渚古城 | Liangzhu Ruins Park | 广阔田野，天际线低 |
| 白塔公园 | Baita Park | 铁轨+樱花（春）+晚霞 |
