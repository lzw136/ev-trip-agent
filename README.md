# ev-trip-agent

<div align="center">

![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)
![Agent](https://img.shields.io/badge/Agent-Multi--Agent-orange.svg)

**🚀 多Agent智能电车自驾行程规划系统**
**Multi-Agent Intelligent EV Trip Planning System**

基于多Agent协作架构，智能整合路线规划、充电站点、费用预算、天气预警等多源信息，为电车自驾出行提供一站式智能规划方案。

[English](#english) | [中文](#中文)

</div>

---

## 📖 Table of Contents

- [Features](#-features)
- [Architecture](#-architecture)
- [Getting Started](#-getting-started)
- [Project Structure](#-project-structure)
- [Usage](#-usage)
- [Configuration](#-configuration)
- [API Reference](#-api-reference)
- [Contributing](#-contributing)
- [License](#-license)

---

## ✨ Features

| Feature | Description |
|---------|-------------|
| 🛣️ **Multi-Route Planning** | 生成多条备选路线，综合考虑距离、时间、费用和景点 |
| 🔌 **Smart Charging** | 智能规划充电站点，识别续航焦虑点，避免电量焦虑 |
| 💰 **Budget Optimization** | 详细费用计算，支持预算控制和优化建议 |
| 🌤️ **Weather Alerts** | 沿途天气实时查询，恶劣天气预警和行程调整建议 |
| 🤖 **Multi-Agent Collaboration** | 5个专业Agent协同工作，长链推理优化 |
| 🚗 **Real EV Scenarios** | 针对真实电车场景设计（如小米SU7） |

---

## 🏗️ Architecture

### Multi-Agent System Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                        Coordinator Agent                            │
│                    (协调Agent - 主控中心)                            │
│  ┌─────────────────────────────────────────────────────────────┐    │
│  │ • 接收用户请求                                              │    │
│  │ • 协调各Agent并行工作                                        │    │
│  │ • 汇总分析结果，进行多轮优化                                  │    │
│  │ • 生成最终行程方案                                           │    │
│  └─────────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────────┘
                                    │
          ┌─────────────────────────┼─────────────────────────┐
          │                         │                         │
          ▼                         ▼                         ▼
┌─────────────────┐      ┌─────────────────┐      ┌─────────────────┐
│   Route Agent   │      │  Charging Agent │      │   Budget Agent  │
│   (路线Agent)    │      │   (充电Agent)   │      │   (预算Agent)   │
├─────────────────┤      ├─────────────────┤      ├─────────────────┤
│ • 路线规划      │      │ • 充电站点规划  │      │ • 费用计算      │
│ • 多路径生成    │◄────►│ • 充电策略制定  │◄────►│ • 预算优化      │
│ • 途经点分析    │      │ • 续航焦虑识别  │      │ • 成本分析      │
└─────────────────┘      └─────────────────┘      └─────────────────┘
          │
          │         ┌─────────────────┐
          └────────►│ Weather Agent   │
                    │  (天气Agent)    │
                    ├─────────────────┤
                    │ • 天气预报查询  │
                    │ • 风险预警      │
                    │ • 行程调整建议  │
                    └─────────────────┘
```

### Data Flow

```
User Request
     │
     ▼
┌──────────────┐
│  Coordinator │
└──────┬───────┘
       │
       ├───────────────────────────────┐
       │                               │
       ▼                               ▼
┌──────────────┐              ┌──────────────┐
│Route Agent   │              │Charging Agent│
│              │              │              │
│  Routes Data │─────────────►│Charging Plans│
└──────────────┘              └──────────────┘
       │                               │
       └───────────┬───────────────────┘
                   │
                   ▼
           ┌──────────────┐
           │Budget Agent  │
           │              │
           │Budget Report │
           └──────────────┘
                   │
                   ▼
           ┌──────────────┐
           │Weather Agent │
           │              │
           │Weather Alerts│
           └──────────────┘
                   │
                   ▼
     ┌─────────────────────────┐
     │  Final Trip Plan Report │
     └─────────────────────────┘
```

---

## 🚀 Getting Started

### Prerequisites

- Python 3.10 or higher
- pip (Python package manager)

### Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/EV-Trip-Planner.git
cd EV-Trip-Planner

# Create virtual environment (recommended)
python -m venv venv
source venv/bin/activate  # Linux/Mac
# or
.\venv\Scripts\activate  # Windows

# Install dependencies
pip install -r requirements.txt

# Copy environment file
cp .env.example .env

# Configure your API keys (optional)
# Edit .env file to add your API keys
```

### Quick Start

```bash
# Interactive mode
python main.py

# Direct input
python main.py 北京 青岛

# Demo mode
python main.py --demo
```

---

## 📁 Project Structure

```
EV-Trip-Planner/
├── README.md              # Project documentation
├── README_CN.md           # 中文文档
├── requirements.txt       # Python dependencies
├── .env.example           # Environment variables template
├── .gitignore             # Git ignore rules
│
├── config/
│   ├── __init__.py
│   └── settings.py        # Configuration management
│
├── agents/                # Multi-Agent System
│   ├── __init__.py
│   ├── base.py            # Agent base class
│   ├── route_agent.py     # Route planning agent
│   ├── charging_agent.py  # Charging planning agent
│   ├── budget_agent.py    # Budget optimization agent
│   ├── weather_agent.py   # Weather alert agent
│   └── coordinator.py     # Coordinator agent
│
├── tools/                 # Tool modules
│   ├── __init__.py
│   ├── map_tool.py        # Map & routing tools
│   ├── charging_tool.py   # Charging station tools
│   ├── weather_tool.py    # Weather query tools
│   └── budget_tool.py     # Budget calculation tools
│
├── data/
│   └── sample_routes.json # Sample route data
│
├── utils/
│   ├── __init__.py
│   └── logger.py          # Logging utilities
│
├── main.py                # Main entry point
└── examples/
    └── demo.py            # Demo scripts
```

---

## 📖 Usage

### Command Line Interface

```bash
# Interactive mode - enter cities manually
python main.py

# Direct mode - specify origin and destination
python main.py 北京 青岛

# Demo mode - use preset examples
python main.py --demo
```

### Python API

```python
from agents import CoordinatorAgent
from config.settings import settings

# Create coordinator
coordinator = CoordinatorAgent()

# Plan a trip
result = coordinator.process({
    "origin": "北京",
    "destination": "青岛",
    "preferences": {
        "start_soc": 95,
        "max_budget": 1500,
        "hotel_level": "舒适"
    },
    "vehicle_config": settings.get_vehicle_config()
})

# Print the report
print(result["report"])
```

### Output Example

```
============================================================
🚗 EV-Trip-Planner 智能电车行程规划报告
============================================================

📅 规划时间: 2024-05-01 10:30:00

------------------------------------------------------------
📍 行程信息
------------------------------------------------------------
起点: 北京
终点: 青岛

------------------------------------------------------------
🛣️ 推荐路线
------------------------------------------------------------
路线名称: 京沪高速线（推荐）
总距离: 800km
预计时长: 8小时
途经城市: 北京 → 天津 → 济南 → 潍坊 → 青岛
途经景点: 八达岭长城, 天津古文化街, 济南趵突泉, 青岛栈桥

------------------------------------------------------------
🔌 充电规划
------------------------------------------------------------

  充电点1: 济南
    站点: 京沪高速济南段服务区充电站
    电量: 32% → 80%
    时长: 约28分钟
    费用: ¥45

  充电点2: 潍坊
    站点: 济青高速潍坊服务区充电站
    电量: 28% → 75%
    时长: 约25分钟
    费用: ¥42

  充电总时长: 53分钟
  充电总费用: ¥87

------------------------------------------------------------
💰 费用预算
------------------------------------------------------------
  过路费: ¥380
  充电费: ¥87
  住宿费: ¥600
  餐饮费: ¥300
  门票费: ¥80

  💵 总计: ¥1447
  📊 每公里成本: ¥1.81

============================================================
祝您旅途愉快！🚗
============================================================
```

---

## ⚙️ Configuration

### Environment Variables

Edit `.env` file to configure:

```env
# API Configuration (optional for mock data mode)
OPENAI_API_KEY=your_api_key_here
OPENAI_BASE_URL=https://api.openai.com/v1

# Map API (高德地图) - Optional
AMAP_API_KEY=your_amap_key_here

# Weather API (和风天气) - Optional
QWEATHER_API_KEY=your_qweather_key_here

# Vehicle Settings
DEFAULT_BATTERY_CAPACITY=100  # kWh
DEFAULT_CONSUMPTION_RATE=15   # kWh/100km
```

### Vehicle Configuration

Default configuration for Xiaomi SU7:

| Parameter | Default Value | Description |
|-----------|--------------|-------------|
| Battery Capacity | 100 kWh | 电池容量 |
| Consumption Rate | 15 kWh/100km | 电耗 |
| Max SOC | 80% | 开始充电阈值 |
| Min SOC | 20% | 最低电量阈值 |
| Charging Power | 120 kW | 快充功率 |

---

## 🔧 API Reference

### Agents

#### CoordinatorAgent

Main agent that orchestrates the planning process.

```python
coordinator = CoordinatorAgent()
result = coordinator.process(context)
```

#### RouteAgent

Generates route options between origin and destination.

```python
route_agent = RouteAgent()
result = route_agent.process({
    "origin": "北京",
    "destination": "青岛",
    "preferences": {}
})
```

#### ChargingAgent

Plans charging stops along the route.

```python
charging_agent = ChargingAgent()
result = charging_agent.process({
    "route": route_data,
    "vehicle_config": vehicle_config,
    "start_soc": 95
})
```

#### BudgetAgent

Calculates trip costs and provides optimization.

```python
budget_agent = BudgetAgent()
result = budget_agent.process({
    "route": route_data,
    "charging_plans": charging_plans,
    "preferences": {}
})
```

#### WeatherAgent

Queries weather forecasts and provides alerts.

```python
weather_agent = WeatherAgent()
result = weather_agent.process({
    "route": route_data,
    "start_date": "2024-05-01"
})
```

### Tools

#### map_tool

- `geocode(location_name)` - Convert location to coordinates
- `search_routes(origin, destination)` - Search for routes
- `calculate_distance(origin, destination)` - Calculate distance

#### charging_tool

- `search_stations(city)` - Search charging stations
- `plan_charging_stops(...)` - Plan charging stops

#### weather_tool

- `get_weather(city, date)` - Get weather for a city
- `get_forecast(cities, days)` - Get multi-day forecast

#### budget_tool

- `calculate_full_budget(...)` - Calculate complete budget
- `optimize_budget(budget, max_budget)` - Optimize budget

---

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

---

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 🙏 Acknowledgments

- Multi-Agent architecture inspired by [AutoGen](https://github.com/microsoft/autogen) and [CrewAI](https://github.com/joaomdmoura/crewAI)
- Route data based on real highway networks
- Charging station data from public APIs

---

<div align="center">

**Made with ❤️ for EV enthusiasts**

</div>

---

# English

## Overview

EV-Trip-Planner is a multi-agent intelligent system for electric vehicle trip planning. It coordinates specialized agents to provide comprehensive trip planning including:

- Route optimization with multiple alternatives
- Smart charging station planning
- Budget calculation and optimization
- Weather alerts and trip adjustments

## Quick Start

```bash
pip install -r requirements.txt
python main.py --demo
```

## Demo Routes

The system includes sample routes for:
- Beijing → Qingdao (800km, ~8 hours)
- Shanghai → Xiamen (1050km, ~10 hours)
- Beijing → Chengdu (1800km, ~18 hours)

## Support

For questions and support, please open an issue on GitHub.

---

<p align="center">
  <a href="#">Back to Top ↑</a>
</p>
