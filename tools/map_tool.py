"""
Map and Route Planning Tool
地图和路线规划工具 - 提供路线查询、距离计算、地点信息等功能
"""
import json
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from pathlib import Path

from config.settings import settings
from utils.logger import default_logger


@dataclass
class Location:
    """地理位置"""
    name: str
    lat: float
    lng: float
    province: str = ""
    city: str = ""
    
    def __str__(self) -> str:
        return f"{self.name}({self.lat:.2f}, {self.lng:.2f})"


@dataclass
class Route:
    """路线数据类"""
    route_id: str
    name: str
    distance: float  # km
    duration: int   # minutes
    tolls: float    # 元
    waypoints: List[Location]
    segments: List[Dict[str, Any]]  # 路线分段
    highlights: List[str]  # 沿途亮点
    
    def get_summary(self) -> str:
        """获取路线摘要"""
        hours = self.duration // 60
        mins = self.duration % 60
        return f"{self.name}: {self.distance}km, 约{hours}小时{mins}分钟, 过路费约{self.tolls:.0f}元"


class MapTool:
    """
    地图工具类
    
    提供路线规划和地图相关的功能。
    支持模拟数据模式和真实API模式（需要配置高德地图API）。
    """
    
    # 热门城市坐标库
    CITY_COORDS = {
        "北京": (39.9042, 116.4074),
        "上海": (31.2304, 121.4737),
        "广州": (23.1291, 113.2644),
        "深圳": (22.5431, 114.0579),
        "天津": (39.3434, 117.3616),
        "杭州": (30.2741, 120.1551),
        "南京": (32.0603, 118.7969),
        "成都": (30.5728, 104.0668),
        "重庆": (29.4316, 106.9123),
        "武汉": (30.5928, 114.3055),
        "西安": (34.3416, 108.9398),
        "青岛": (36.0671, 120.3826),
        "厦门": (24.4798, 118.0894),
        "苏州": (31.2989, 120.5853),
        "长沙": (28.2282, 112.9388),
        "郑州": (34.7466, 113.6253),
        "济南": (36.6512, 117.1205),
        "大连": (38.9140, 121.6147),
        "沈阳": (41.8057, 123.4328),
        "昆明": (25.0406, 102.7129),
    }
    
    def __init__(self):
        self.logger = default_logger
        self.use_mock = settings.USE_MOCK_DATA or not settings.AMAP_API_KEY
        self._load_sample_routes()
    
    def _load_sample_routes(self):
        """加载示例路线数据"""
        sample_file = settings.DATA_DIR / "sample_routes.json"
        if sample_file.exists():
            with open(sample_file, 'r', encoding='utf-8') as f:
                self.sample_data = json.load(f)
        else:
            self.sample_data = self._get_default_routes()
    
    def _get_default_routes(self) -> Dict[str, Any]:
        """获取默认的路线数据"""
        return {
            "beijing_qingdao": {
                "routes": [
                    {
                        "route_id": "bj_qd_1",
                        "name": "京沪高速线（推荐）",
                        "distance": 800,
                        "duration": 480,
                        "tolls": 380,
                        "waypoints": ["北京", "天津", "济南", "潍坊", "青岛"],
                        "highlights": ["八达岭长城", "天津古文化街", "青岛栈桥"],
                        "segments": [
                            {"from": "北京", "to": "天津", "distance": 130, "highway": "京沪高速"},
                            {"from": "天津", "to": "济南", "distance": 310, "highway": "京沪高速"},
                            {"from": "济南", "to": "潍坊", "distance": 210, "highway": "济青高速"},
                            {"from": "潍坊", "to": "青岛", "distance": 150, "highway": "济青高速"}
                        ]
                    },
                    {
                        "route_id": "bj_qd_2",
                        "name": "沿海高速线（风景好）",
                        "distance": 850,
                        "duration": 510,
                        "tolls": 350,
                        "waypoints": ["北京", "唐山", "秦皇岛", "葫芦岛", "锦州", "大连", "轮渡", "烟台", "青岛"],
                        "highlights": ["秦皇岛海滩", "大连星海广场", "烟台蓬莱阁"],
                        "segments": [
                            {"from": "北京", "to": "唐山", "distance": 150, "highway": "京哈高速"},
                            {"from": "唐山", "to": "秦皇岛", "distance": 100, "highway": "京哈高速"},
                            {"from": "秦皇岛", "to": "大连", "distance": 200, "highway": "轮渡"},
                            {"from": "大连", "to": "青岛", "distance": 400, "highway": "烟海高速+青银高速"}
                        ]
                    },
                    {
                        "route_id": "bj_qd_3",
                        "name": "济青复线（最快）",
                        "distance": 780,
                        "duration": 450,
                        "tolls": 400,
                        "waypoints": ["北京", "廊坊", "沧州", "德州", "济南", "青岛"],
                        "highways": ["京台高速", "济广高速", "青银高速"],
                        "segments": [
                            {"from": "北京", "to": "济南", "distance": 420, "highway": "京台高速+济广高速"},
                            {"from": "济南", "to": "青岛", "distance": 360, "highway": "青银高速"}
                        ]
                    }
                ]
            },
            "shanghai_xiamen": {
                "routes": [
                    {
                        "route_id": "sh_xm_1",
                        "name": "沈海高速线（推荐）",
                        "distance": 1050,
                        "duration": 600,
                        "tolls": 520,
                        "waypoints": ["上海", "嘉兴", "杭州", "宁波", "台州", "温州", "福州", "泉州", "厦门"],
                        "highlights": ["西湖", "普陀山", "武夷山"],
                        "segments": [
                            {"from": "上海", "to": "杭州", "distance": 180, "highway": "沪杭高速"},
                            {"from": "杭州", "to": "宁波", "distance": 150, "highway": "杭甬高速"},
                            {"from": "宁波", "to": "福州", "distance": 450, "highway": "沈海高速"},
                            {"from": "福州", "to": "厦门", "distance": 270, "highway": "沈海高速"}
                        ]
                    }
                ]
            }
        }
    
    def geocode(self, location_name: str) -> Optional[Location]:
        """
        地址编码 - 将地名转换为坐标
        
        Args:
            location_name: 地点名称
        
        Returns:
            Location: 位置对象，如果找不到返回None
        """
        # 尝试精确匹配
        for city_name, coords in self.CITY_COORDS.items():
            if city_name in location_name or location_name in city_name:
                return Location(
                    name=city_name,
                    lat=coords[0],
                    lng=coords[1],
                    province=self._get_province(city_name)
                )
        
        self.logger.warning(f"未找到地点坐标: {location_name}")
        return None
    
    def _get_province(self, city: str) -> str:
        """获取城市所属省份"""
        province_map = {
            "北京": "北京", "上海": "上海", "天津": "天津", "重庆": "重庆",
            "青岛": "山东", "济南": "山东", "大连": "辽宁", "沈阳": "辽宁",
            "杭州": "浙江", "宁波": "浙江", "厦门": "福建", "福州": "福建",
            "广州": "广东", "深圳": "广东", "南京": "江苏", "苏州": "江苏",
            "成都": "四川", "昆明": "云南", "西安": "陕西", "长沙": "湖南",
            "武汉": "湖北", "郑州": "河南"
        }
        return province_map.get(city, "")
    
    def calculate_distance(self, origin: Location, destination: Location) -> float:
        """
        计算两点间的直线距离（简化版本）
        
        实际应使用真实路线距离，这里使用Haversine公式估算
        
        Args:
            origin: 起点
            destination: 终点
        
        Returns:
            float: 距离（公里）
        """
        import math
        
        R = 6371  # 地球半径(km)
        
        lat1, lon1 = math.radians(origin.lat), math.radians(origin.lng)
        lat2, lon2 = math.radians(destination.lat), math.radians(destination.lng)
        
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        
        a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon/2)**2
        c = 2 * math.asin(math.sqrt(a))
        
        return R * c
    
    def search_routes(self, origin: str, destination: str, **kwargs) -> List[Route]:
        """
        搜索从起点到终点的路线
        
        Args:
            origin: 出发城市
            destination: 目的城市
        
        Returns:
            List[Route]: 路线列表
        """
        self.logger.info(f"搜索路线: {origin} -> {destination}")
        
        # 尝试从示例数据中查找
        route_key = f"{origin}_{destination}"
        reverse_key = f"{destination}_{origin}"
        
        # 检查正向和反向
        for key in [route_key, reverse_key]:
            # 简化key用于匹配
            for data_key in self.sample_data.keys():
                if all(city in data_key for city in [origin[:2], destination[:2]]):
                    routes_data = self.sample_data[data_key]["routes"]
                    return [self._parse_route(r) for r in routes_data]
        
        # 如果没有预存数据，生成模拟路线
        return self._generate_mock_route(origin, destination)
    
    def _parse_route(self, route_data: Dict) -> Route:
        """解析路线数据"""
        waypoints = []
        for name in route_data.get("waypoints", []):
            loc = self.geocode(name)
            if loc:
                waypoints.append(loc)
        
        return Route(
            route_id=route_data["route_id"],
            name=route_data["name"],
            distance=route_data["distance"],
            duration=route_data["duration"],
            tolls=route_data["tolls"],
            waypoints=waypoints,
            segments=route_data.get("segments", []),
            highlights=route_data.get("highlights", [])
        )
    
    def _generate_mock_route(self, origin: str, destination: str) -> List[Route]:
        """生成模拟路线（当没有预存数据时）"""
        origin_loc = self.geocode(origin)
        dest_loc = self.geocode(destination)
        
        if not origin_loc or not dest_loc:
            return []
        
        distance = self.calculate_distance(origin_loc, dest_loc)
        # 直线距离乘以1.3系数估算实际路线距离
        actual_distance = distance * 1.3
        duration = int(actual_distance / 80 * 60)  # 假设平均时速80km/h
        tolls = actual_distance * settings.TOLL_RATE
        
        route = Route(
            route_id=f"{origin[:2]}_{destination[:2]}_1",
            name=f"{origin}到{destination}推荐路线",
            distance=round(actual_distance),
            duration=duration,
            tolls=round(tolls, 2),
            waypoints=[origin_loc, dest_loc],
            segments=[{
                "from": origin,
                "to": destination,
                "distance": round(actual_distance),
                "highway": "高速公路"
            }],
            highlights=[]
        )
        
        return [route]
    
    def get_route_waypoints(self, route: Route) -> List[Tuple[str, float, float]]:
        """
        获取路线的关键节点坐标
        
        Args:
            route: 路线对象
        
        Returns:
            List[Tuple[str, float, float]]: [(名称, 纬度, 经度), ...]
        """
        return [(wp.name, wp.lat, wp.lng) for wp in route.waypoints]


# 创建全局工具实例
map_tool = MapTool()
