"""
Agent Base Class for EV-Trip-Planner
Agent基类 - 所有Agent的父类，定义Agent的基本行为和消息传递机制
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
from datetime import datetime
import json

from utils.logger import default_logger


@dataclass
class Message:
    """
    Agent之间传递的消息类
    
    Attributes:
        sender: 发送者名称
        receiver: 接收者名称 ("*" 表示广播)
        content: 消息内容
        msg_type: 消息类型 (request, response, info, warning, error)
        timestamp: 时间戳
        metadata: 附加元数据
    """
    sender: str
    receiver: str
    content: Any
    msg_type: str = "info"
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            "sender": self.sender,
            "receiver": self.receiver,
            "content": self.content,
            "msg_type": self.msg_type,
            "timestamp": self.timestamp,
            "metadata": self.metadata
        }
    
    def __str__(self) -> str:
        """友好的字符串表示"""
        return f"[{self.sender} -> {self.receiver}] {self.msg_type.upper()}: {self.content}"


class Agent(ABC):
    """
    Agent基类
    
    提供所有Agent共有的功能：
    - 消息收发机制
    - 日志记录
    - 状态管理
    - LLM调用接口
    """
    
    def __init__(self, name: str, description: str = ""):
        """
        初始化Agent
        
        Args:
            name: Agent名称
            description: Agent功能描述
        """
        self.name = name
        self.description = description
        self.logger = default_logger
        self.messages: List[Message] = []  # 消息历史
        self.state: Dict[str, Any] = {}    # Agent状态
        self._setup()
    
    def _setup(self):
        """子类可重写的初始化逻辑"""
        self.logger.info(f"{self.name} initialized: {self.description}")
    
    def send_message(self, receiver: str, content: Any, msg_type: str = "info", metadata: Dict = None) -> Message:
        """
        发送消息给另一个Agent
        
        Args:
            receiver: 接收者名称
            content: 消息内容
            msg_type: 消息类型
            metadata: 附加元数据
        
        Returns:
            Message: 发送的消息对象
        """
        message = Message(
            sender=self.name,
            receiver=receiver,
            content=content,
            msg_type=msg_type,
            metadata=metadata or {}
        )
        self.messages.append(message)
        self.logger.debug(f"{self.name} -> {receiver}: {msg_type}")
        return message
    
    def receive_message(self, message: Message) -> None:
        """
        接收来自其他Agent的消息
        
        Args:
            message: 接收到的消息
        """
        self.messages.append(message)
        self.logger.debug(f"{self.name} received from {message.sender}: {message.msg_type}")
    
    def broadcast(self, content: Any, msg_type: str = "info", metadata: Dict = None) -> Message:
        """
        广播消息给所有Agent
        
        Args:
            content: 消息内容
            msg_type: 消息类型
            metadata: 附加元数据
        
        Returns:
            Message: 发送的消息对象
        """
        return self.send_message("*", content, msg_type, metadata)
    
    def get_messages_by_sender(self, sender: str) -> List[Message]:
        """获取来自特定发送者的所有消息"""
        return [m for m in self.messages if m.sender == sender]
    
    def get_messages_by_type(self, msg_type: str) -> List[Message]:
        """获取特定类型的所有消息"""
        return [m for m in self.messages if m.msg_type == msg_type]
    
    @abstractmethod
    def process(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        处理任务的核心方法，子类必须实现
        
        Args:
            context: 包含任务上下文信息的字典
        
        Returns:
            Dict: 处理结果
        """
        pass
    
    def call_llm(self, prompt: str, system_prompt: str = "", temperature: float = 0.7) -> str:
        """
        调用LLM API
        
        这个方法可以被重写以支持不同的LLM后端。
        默认实现使用OpenAI兼容API。
        
        Args:
            prompt: 用户提示
            system_prompt: 系统提示
            temperature: 温度参数
        
        Returns:
            str: LLM响应文本
        """
        # 如果没有配置API_KEY，返回模拟响应
        from config.settings import settings
        if not settings.OPENAI_API_KEY:
            return self._mock_llm_response(prompt, system_prompt)
        
        try:
            from openai import OpenAI
            client = OpenAI(
                api_key=settings.OPENAI_API_KEY,
                base_url=settings.OPENAI_BASE_URL
            )
            
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})
            
            response = client.chat.completions.create(
                model=settings.OPENAI_MODEL,
                messages=messages,
                temperature=temperature
            )
            return response.choices[0].message.content
        except Exception as e:
            self.logger.warning(f"LLM调用失败，使用模拟响应: {e}")
            return self._mock_llm_response(prompt, system_prompt)
    
    def _mock_llm_response(self, prompt: str, system_prompt: str = "") -> str:
        """
        生成模拟的LLM响应（当没有API密钥时使用）
        
        Args:
            prompt: 用户提示
            system_prompt: 系统提示
        
        Returns:
            str: 模拟响应
        """
        # 根据不同的提示内容返回适当的模拟响应
        if "路线" in prompt or "route" in prompt.lower():
            return "根据分析，已规划出最优路线方案，包含多个备选路径。"
        elif "充电" in prompt or "charging" in prompt.lower():
            return "已规划充电站点，确保旅途无忧。"
        elif "预算" in prompt or "budget" in prompt.lower():
            return "已完成预算优化方案。"
        elif "天气" in prompt or "weather" in prompt.lower():
            return "天气状况分析完成，未发现重大风险。"
        else:
            return "已完成分析处理。"
    
    def update_state(self, key: str, value: Any) -> None:
        """更新Agent状态"""
        self.state[key] = value
    
    def get_state(self, key: str, default: Any = None) -> Any:
        """获取Agent状态"""
        return self.state.get(key, default)
    
    def clear_messages(self) -> None:
        """清空消息历史"""
        self.messages.clear()
    
    def __repr__(self) -> str:
        return f"<{self.__class__.__name__}(name='{self.name}')>"
