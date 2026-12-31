# -*- coding: utf-8 -*-
"""
GitHub 技能仓库爬虫模块
"""

import re
import json
import time
import logging
from typing import List, Dict, Optional, Tuple
from datetime import datetime
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

from config import (
    GITHUB_RAW_README_URL,
    REQUEST_TIMEOUT,
    RETRY_TIMES,
    RETRY_DELAY
)


class SkillCrawler:
    """技能爬虫类"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
    
    def fetch_readme(self) -> Optional[str]:
        """获取 README 内容"""
        for attempt in range(RETRY_TIMES):
            try:
                self.logger.info(f"正在获取 README 内容 (尝试 {attempt + 1}/{RETRY_TIMES})")
                response = self.session.get(
                    GITHUB_RAW_README_URL,
                    timeout=REQUEST_TIMEOUT
                )
                response.raise_for_status()
                response.encoding = 'utf-8'
                self.logger.info("成功获取 README 内容")
                return response.text
            except Exception as e:
                self.logger.error(f"获取 README 失败: {e}")
                if attempt < RETRY_TIMES - 1:
                    time.sleep(RETRY_DELAY)
        return None
    
    @staticmethod
    def _parse_link_row(line: str) -> Optional[Tuple[str, str, str]]:
        """解析 `[name](link) - description`，按括号配对提取 link 以支持嵌套括号。"""
        sep = line.find('](')
        if sep < 0:
            return None
        name = line[1:sep].strip()  # 跳过开头的 '['
        if not name:
            return None

        depth, start, idx = 1, sep + 2, sep + 2
        while idx < len(line) and depth > 0:
            ch = line[idx]
            if ch == '(':
                depth += 1
            elif ch == ')':
                depth -= 1
                if depth == 0:
                    break
            idx += 1
        if depth != 0:
            return None

        link = line[start:idx].strip()
        rest = line[idx + 1:].strip()
        desc_match = re.match(r'^[-–—]\s*(.+)$', rest)
        description = desc_match.group(1).strip() if desc_match else ''
        if not link or not description:
            return None
        return name, link, description

    def parse_markdown_table(self, markdown_text: str) -> List[Dict]:
        """解析 Markdown 格式的技能列表"""
        skills = []
        current_category = None
        
        # 按行分割
        lines = markdown_text.split('\n')
        
        for i, line in enumerate(lines):
            line = line.strip()
            
            # 检测分类标题（## 或 ###）
            if line.startswith('###') or line.startswith('##'):
                current_category = line.lstrip('#').strip()
                self.logger.debug(f"发现分类: {current_category}")
                continue
            
            # 跳过非列表项
            if not line.startswith('-'):
                continue
            
            # 解析技能行
            # 格式1: - **[name](link)** - description
            # 格式2: - [name](link) - description
            # 移除开头的 "- " 和可能的 "**"
            line = line[1:].strip()  # 移除 "-"
            line = line.replace('**', '')  # 移除粗体标记
            
            # 提取链接和描述（支持 URL 中的平衡括号，如 foo_(bar)）
            entry = self._parse_link_row(line)
            if entry and current_category:
                name, link, description = entry

                skill = {
                    'name': name,
                    'description': description,
                    'link': link,
                    'category': current_category,
                    'source': 'VoltAgent/awesome-agent-skills',
                    'crawled_at': datetime.now().isoformat()
                }
                skills.append(skill)
                self.logger.debug(f"解析技能: {name}")
        
        self.logger.info(f"共解析出 {len(skills)} 个技能")
        return skills
    
    def crawl(self) -> Optional[List[Dict]]:
        """执行爬取任务"""
        self.logger.info("开始爬取技能数据")
        
        # 获取 README
        readme_content = self.fetch_readme()
        if not readme_content:
            self.logger.error("无法获取 README 内容")
            return None
        
        # 解析技能列表
        skills = self.parse_markdown_table(readme_content)
        
        if not skills:
            self.logger.warning("未解析到任何技能数据")
            return None
        
        self.logger.info(f"爬取完成，共获取 {len(skills)} 个技能")
        return skills
    
    def validate_skill(self, skill: Dict) -> bool:
        """验证技能数据完整性"""
        required_fields = ['name', 'description', 'link', 'category']
        for field in required_fields:
            if not skill.get(field):
                self.logger.warning(f"技能数据缺少字段 {field}: {skill}")
                return False

        # 仅允许 http(s) 链接，阻断 javascript:/data: 等危险协议从上游进入本地数据
        link = str(skill['link']).strip()
        try:
            parsed = urlparse(link)
        except ValueError:
            self.logger.warning(f"技能链接解析失败: {link}")
            return False
        if parsed.scheme.lower() not in ('http', 'https') or not parsed.netloc:
            self.logger.warning(f"技能链接协议或主机非法: {link}")
            return False
        return True
    
    def filter_valid_skills(self, skills: List[Dict]) -> List[Dict]:
        """过滤有效的技能数据"""
        valid_skills = [s for s in skills if self.validate_skill(s)]
        self.logger.info(f"有效技能数: {len(valid_skills)}/{len(skills)}")
        return valid_skills
