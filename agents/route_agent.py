"""
Route Agent - 路线规划Agent
负责分析起点终点，生成多条备选路线方案
"""
from typing import List, Dict, Any, Optional
from agents.base import Agent
from tools.map_tool import map_tool, Route


class RouteAgent(Agent):
    """
    路线规划Agent
    
    职责：
    1. 分析出发地和目的地的位置信息
    2. 查询并生成多条备选路线
    3. 评估各路线的特点（距离、时间、途经景点等）
    4. 为其他Agent提供路线数据支持
    """
    
    def __init__(self):
        super().__init__(
            name="RouteAgent",
            description="负责路线规划和路径分析"
        )
        self.map_tool = map_tool
    
    def process(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        处理路线规划任务
        
        Args:
            context: 包含以下键的上下文:
                - origin: 出发城市
                - destination: 目的城市
                - preferences: 用户偏好（可选）
        
        Returns:
            Dict: 路线规划结果
        """
        origin = context.get("origin")
        destination = context.get("destination")
        preferences = context.get("preferences", {})
        
        self.logger.info(f"开始规划路线: {origin} -> {destination}")
        
        # 1. 解析起点和终点坐标
        origin_location = self.map_tool.geocode(origin)
        dest_location = self.map_tool.geocode(destination)
        
        if not origin_location or not dest_location:
            self.logger.error(f"无法识别起点或终点: {origin}, {destination}")
            return {
                "success": False,
                "error": f"无法识别城市: {origin} 或 {destination}",
                "routes": []
            }
        
        # 2. 搜索多条备选路线
        routes = self.map_tool.search_routes(origin, destination)
        
        if not routes:
            # 如果没有找到路线，生成一条默认路线
            routes = self._generate_fallback_route(origin_location, dest_location)
        
        # 3. 分析每条路线
        route_analysis = []
        for i, route in enumerate(routes):
            analysis = self._analyze_route(route, preferences)
            analysis["route_index"] = i
            route_analysis.append(analysis)
        
        # 4. 按用户偏好排序
        route_analysis = self._rank_routes(route_analysis, preferences)
        
        self.logger.info(f"找到 {len(route_analysis)} 条备选路线")
        
        return {
            "success": True,
            "origin": origin,
            "destination": destination,
            "origin_coords": (origin_location.lat, origin_location.lng),
            "destination_coords": (dest_location.lat, dest_location.lng),
            "routes": route_analysis,
            "recommended_route": route_analysis[0] if route_analysis else None
        }
    
    def _analyze_route(self, route: Route, preferences: Dict) -> Dict[str, Any]:
        """
        分析单条路线的特点
        
        Args:
            route: 路线对象
            preferences: 用户偏好
        
        Returns:
            Dict: 路线分析结果
        """
        # 计算评分因子
        distance_score = max(0, 100 - route.distance / 10)
        time_score = max(0, 100 - route.duration / 6)  # 假设6小时是极限
        toll_score = max(0, 100 - route.tolls / 5)  # 假设500元是极限
        
        # 综合评分（可调整权重）
        weights = preferences.get("route_weights", {
            "distance": 0.4,
            "time": 0.3,
            "toll": 0.2,
            "scenic": 0.1
        })
        
        scenic_score = min(100, len(route.highlights) * 20)
        
        total_score = (
            distance_score * weights.get("distance", 0.4) +
            time_score * weights.get("time", 0.3) +
            toll_score * weights.get("toll", 0.2) +
            scenic_score * weights.get("scenic", 0.1)
        )
        
        return {
            "route_id": route.route_id,
            "route_name": route.name,
            "distance": route.distance,
            "duration": route.duration,
            "duration_formatted": self._format_duration(route.duration),
            "tolls": route.tolls,
            "waypoints": [wp.name for wp in route.waypoints],
            "segments": route.segments,
            "highlights": route.highlights,
            "scores": {
                "total": round(total_score, 1),
                "distance": round(distance_score, 1),
                "time": round(time_score, 1),
                "toll": round(toll_score, 1),
                "scenic": scenic_score
            },
            "features": self._extract_features(route)
        }
    
    def _extract_features(self, route: Route) -> List[str]:
        """提取路线特色"""
        features = []
        
        if "推荐" in route.name or route.distance < 850:
            features.append("✅ 距离较短")
        
        if "快" in route.name or route.duration < 500:
            features.append("⚡ 用时较短")
        
        if route.highlights:
            if len(route.highlights) >= 3:
                features.append(f"🏞️ 途经{len(route.highlights)}个景点")
        
        if route.segments:
            has_ferry = any("轮渡" in seg.get("highway", "") for seg in route.segments)
            if has_ferry:
                features.append("⛴️ 包含轮渡")
        
        if route.tolls < 400:
            features.append("💰 过路费较低")
        
        return features
    
    def _rank_routes(self, routes: List[Dict], preferences: Dict) -> List[Dict]:
        """根据偏好对路线排序"""
        # 如果用户指定了偏好，按偏好排序
        # 否则按综合评分排序
        return sorted(routes, key=lambda x: x["scores"]["total"], reverse=True)
    
    def _format_duration(self, minutes: int) -> str:
        """格式化时长"""
        hours = minutes // 60
        mins = minutes % 60
        if hours > 0 and mins > 0:
            return f"{hours}小时{mins}分钟"
        elif hours > 0:
            return f"{hours}小时"
        else:
            return f"{mins}分钟"
    
    def _generate_fallback_route(self, origin, destination) -> List[Route]:
        """生成备用路线"""
        distance = self.map_tool.calculate_distance(origin, destination)
        actual_distance = distance * 1.3
        duration = int(actual_distance / 80 * 60)
        tolls = actual_distance * 0.5
        
        return [
            Route(
                route_id="fallback_1",
                name=f"{origin.name}到{destination.name}直线路线",
                distance=round(actual_distance),
                duration=duration,
                tolls=round(tolls, 2),
                waypoints=[origin, destination],
                segments=[{
                    "from": origin.name,
                    "to": destination.name,
                    "distance": round(actual_distance),
                    "highway": "高速公路"
                }],
                highlights=[]
            )
        ]
    
    def get_route_summary(self, route_data: Dict) -> str:
        """生成路线摘要文本"""
        if not route_data:
            return "暂无路线数据"
        
        lines = [
            f"\n{'='*50}",
            f"🚗 路线: {route_data.get('route_name', '未知路线')}",
            f"{'='*50}",
            f"📍 距离: {route_data.get('distance', 0)}km",
            f"⏱️ 时长: {route_data.get('duration_formatted', '未知')}",
            f"💰 过路费: ¥{route_data.get('tolls', 0):.0f}",
        ]
        
        waypoints = route_data.get('waypoints', [])
        if waypoints:
            lines.append(f"🛣️ 途经: {' → '.join(waypoints)}")
        
        features = route_data.get('features', [])
        if features:
            lines.append(f"✨ 特色: {', '.join(features)}")
        
        highlights = route_data.get('highlights', [])
        if highlights:
            lines.append(f"🏞️ 景点: {', '.join(highlights[:3])}")
        
        scores = route_data.get('scores', {})
        if scores:
            lines.append(f"📊 综合评分: {scores.get('total', 0):.1f}/100")
        
        return "\n".join(lines)
