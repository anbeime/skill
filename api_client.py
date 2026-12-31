# -*- coding: utf-8 -*-
"""
技能商店 API 集成模块
"""

import logging
from urllib.parse import quote
import requests
from typing import List, Dict, Optional

from config import SKILL_STORE_API_URL, SKILL_STORE_API_KEY, REQUEST_TIMEOUT


class SkillStoreAPI:
    """技能商店 API 客户端"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.api_url = SKILL_STORE_API_URL
        self.api_key = SKILL_STORE_API_KEY
        self.session = requests.Session()
        
        # 设置认证头
        if self.api_key:
            self.session.headers.update({
                'Authorization': f'Bearer {self.api_key}',
                'Content-Type': 'application/json'
            })
    
    def push_skills(self, skills: List[Dict]) -> bool:
        """
        推送技能数据到技能商店
        
        Args:
            skills: 技能列表
            
        Returns:
            bool: 是否成功
        """
        if not self.api_url or self.api_url == "http://localhost:8000/api/skills":
            self.logger.warning("API URL 未配置或使用默认值，跳过推送")
            return False
        
        try:
            self.logger.info(f"正在推送 {len(skills)} 个技能到技能商店...")
            
            # 批量推送
            response = self.session.post(
                f"{self.api_url.rstrip('/')}/batch",
                json={'skills': skills},
                timeout=REQUEST_TIMEOUT
            )
            
            response.raise_for_status()
            result = response.json()
            
            self.logger.info(f"推送成功: {result}")
            return True
        
        except requests.exceptions.RequestException as e:
            self.logger.error(f"推送失败: {e}")
            return False
    
    def update_skill(self, skill: Dict) -> bool:
        """
        更新单个技能
        
        Args:
            skill: 技能数据
            
        Returns:
            bool: 是否成功
        """
        if not self.api_url or self.api_url == "http://localhost:8000/api/skills":
            return False

        skill_id = skill.get('name') if isinstance(skill, dict) else None
        if not skill_id:
            self.logger.error("更新技能失败: 缺少 name 字段")
            return False

        try:
            # 技能名可能含 /、?、#、空格等字符，必须按路径段编码，避免路径注入
            encoded_name = quote(str(skill_id), safe='')
            response = self.session.put(
                f"{self.api_url.rstrip('/')}/{encoded_name}",
                json=skill,
                timeout=REQUEST_TIMEOUT
            )

            response.raise_for_status()
            return True

        except requests.exceptions.RequestException as e:
            self.logger.error(f"更新技能 {skill_id} 失败: {e}")
            return False
    
    def delete_skill(self, skill_name: str) -> bool:
        """
        删除技能
        
        Args:
            skill_name: 技能名称
            
        Returns:
            bool: 是否成功
        """
        if not self.api_url or self.api_url == "http://localhost:8000/api/skills":
            return False

        if not skill_name:
            self.logger.error("删除技能失败: 名称为空")
            return False

        try:
            encoded_name = quote(str(skill_name), safe='')
            response = self.session.delete(
                f"{self.api_url.rstrip('/')}/{encoded_name}",
                timeout=REQUEST_TIMEOUT
            )

            response.raise_for_status()
            return True

        except requests.exceptions.RequestException as e:
            self.logger.error(f"删除技能 {skill_name} 失败: {e}")
            return False
    
    def sync_skills(self, local_skills: List[Dict]) -> Dict:
        """
        同步技能到技能商店
        
        Args:
            local_skills: 本地技能列表
            
        Returns:
            Dict: 同步统计信息
        """
        if not self.api_url or self.api_url == "http://localhost:8000/api/skills":
            self.logger.warning("API 未配置，跳过同步")
            return {'synced': False, 'reason': 'API not configured'}
        
        try:
            # 获取远程技能列表
            response = self.session.get(
                self.api_url,
                timeout=REQUEST_TIMEOUT
            )
            response.raise_for_status()
            payload = response.json()
            if not isinstance(payload, dict) or not isinstance(payload.get('skills', []), list):
                self.logger.error("远程 API 响应结构异常（期望含 skills 列表的 JSON 对象），跳过同步")
                return {'synced': False, 'error': 'unexpected response structure'}
            remote_skills = payload.get('skills', [])

            # 跳过缺 name 或非 dict 的记录，避免 KeyError / TypeError 中断整轮同步
            valid_local = [s for s in (local_skills or []) if isinstance(s, dict) and s.get('name')]
            local_by_name = {s['name']: s for s in valid_local}
            remote_names = {s.get('name') for s in remote_skills
                            if isinstance(s, dict) and s.get('name')}

            # 比较差异
            local_names = set(local_by_name)
            to_add = local_names - remote_names
            to_remove = remote_names - local_names
            to_update = local_names & remote_names

            stats = {
                'added': 0,
                'updated': 0,
                'deleted': 0,
                'failed': 0
            }

            # 添加新技能（PUT 在服务端不存在时创建）
            for name in to_add:
                if self.update_skill(local_by_name[name]):
                    stats['added'] += 1
                else:
                    stats['failed'] += 1

            # 更新现有技能
            for name in to_update:
                if self.update_skill(local_by_name[name]):
                    stats['updated'] += 1
                else:
                    stats['failed'] += 1
            
            # 删除已移除的技能
            for name in to_remove:
                if self.delete_skill(name):
                    stats['deleted'] += 1
                else:
                    stats['failed'] += 1
            
            self.logger.info(f"同步完成: {stats}")
            return stats
        
        except Exception as e:
            self.logger.error(f"同步失败: {e}")
            return {'synced': False, 'error': str(e)}
