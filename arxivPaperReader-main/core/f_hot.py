"""
热点预测结合数据可视化分析模块
"""
import json
import os
import matplotlib.pyplot as plt
import matplotlib
matplotlib.rcParams['font.sans-serif'] = ['Arial Unicode MS', 'SimHei', 'DejaVu Sans']
matplotlib.rcParams['axes.unicode_minus'] = False
import seaborn as sns
import pandas as pd
from typing import List, Dict
from datetime import datetime
import numpy as np
import re
from collections import Counter, defaultdict

class HotTrendAnalyzer:
    """热点趋势分析器"""
    
    def __init__(self):
        self.output_dir = "output/trend_analysis"
        os.makedirs(self.output_dir, exist_ok=True)
    
    def analyze_trends_and_visualize(self, search_query: str, papers: List[Dict]) -> Dict:
        """分析热点趋势并生成可视化"""
        if not papers:
            return {}
        
        try:
            # 1. 获取最高类别的两个和主题的两个
            top_categories, top_topics = self._get_top_categories_and_topics(papers)
            
            # 2. 按时间排序各查20篇论文
            category_papers = self._search_papers_by_categories(top_categories, 20)
            topic_papers = self._search_papers_by_topics(top_topics, 20)
            
            # 3. 按时间画折线图（四条线）
            chart_path = self._create_trend_chart(category_papers, topic_papers, top_categories, top_topics)
            
            return {
                "search_query": search_query,
                "top_categories": top_categories,
                "top_topics": top_topics,
                "chart_path": chart_path,
                "generated_at": datetime.now().isoformat()
            }
            
        except Exception as e:
            print(f"热点趋势分析失败: {str(e)}")
            return {"error": str(e)}
    
    def _get_top_categories_and_topics(self, papers: List[Dict]) -> tuple:
        """获取最高类别的两个和主题的两个"""
        if not papers:
            return [], []
        
        # 统计分类频率
        category_counts = {}
        for paper in papers:
            categories = paper.get('categories', [])
            for category in categories:
                category_counts[category] = category_counts.get(category, 0) + 1
        
        # 获取前两个最高分类
        top_categories = sorted(category_counts.items(), key=lambda x: x[1], reverse=True)[:2]
        top_categories = [cat[0] for cat in top_categories]
        
        # 统计主题频率（从标题中提取）
        topic_counts = {}
        for paper in papers:
            title = str(paper.get('title', '')).lower()
            words = title.split()
            for word in words:
                if len(word) > 4:  # 长度大于4的词
                    topic_counts[word] = topic_counts.get(word, 0) + 1
        
        # 获取前两个最高主题
        top_topics = sorted(topic_counts.items(), key=lambda x: x[1], reverse=True)[:2]
        top_topics = [topic[0] for topic in top_topics]
        
        return top_categories, top_topics
    
    def _search_papers_by_categories(self, categories: List[str], limit: int = 20) -> Dict[str, List[Dict]]:
        """按分类搜索论文"""
        import requests
        import re
        
        category_papers = {}
        
        for category in categories:
            try:
                # 使用ArXiv API按分类搜索
                url = f"http://export.arxiv.org/api/query"
                params = {
                    'search_query': f'cat:{category}',
                    'start': 0,
                    'max_results': limit,
                    'sortBy': 'submittedDate',
                    'sortOrder': 'descending'
                }
                
                response = requests.get(url, params=params, timeout=10)
                if response.status_code == 200:
                    papers = self._parse_arxiv_xml(response.text)
                    category_papers[category] = papers
                else:
                    category_papers[category] = []
                    
            except Exception as e:
                print(f"搜索分类 {category} 失败: {str(e)}")
                category_papers[category] = []
        
        return category_papers
    
    def _search_papers_by_topics(self, topics: List[str], limit: int = 20) -> Dict[str, List[Dict]]:
        """按主题搜索论文"""
        import requests
        
        topic_papers = {}
        
        for topic in topics:
            try:
                # 使用ArXiv API按主题搜索
                url = f"http://export.arxiv.org/api/query"
                params = {
                    'search_query': topic,
                    'start': 0,
                    'max_results': limit,
                    'sortBy': 'submittedDate',
                    'sortOrder': 'descending'
                }
                
                response = requests.get(url, params=params, timeout=10)
                if response.status_code == 200:
                    papers = self._parse_arxiv_xml(response.text)
                    topic_papers[topic] = papers
                else:
                    topic_papers[topic] = []
                    
            except Exception as e:
                print(f"搜索主题 {topic} 失败: {str(e)}")
                topic_papers[topic] = []
        
        return topic_papers
    
    def _parse_arxiv_xml(self, xml_content: str) -> List[Dict]:
        """解析ArXiv XML响应"""
        try:
            papers = []
            entries = re.findall(r'<entry>(.*?)</entry>', xml_content, re.DOTALL)
            
            for entry in entries:
                title_match = re.search(r'<title>(.*?)</title>', entry)
                published_match = re.search(r'<published>(.*?)</published>', entry)
                
                if title_match and published_match:
                    paper = {
                        'title': title_match.group(1).strip(),
                        'published': published_match.group(1).strip()
                    }
                    papers.append(paper)
            
            return papers
        except Exception as e:
            print(f"XML解析失败: {str(e)}")
            return []
    
    
    def _create_trend_chart(self, category_papers: Dict[str, List[Dict]], topic_papers: Dict[str, List[Dict]], 
                           top_categories: List[str], top_topics: List[str]) -> str:
        """创建四条线的趋势图"""
        try:
            plt.figure(figsize=(14, 8))
            
            # 处理分类数据
            for i, category in enumerate(top_categories):
                if category in category_papers:
                    papers = category_papers[category]
                    if papers:
                        # 按时间统计
                        df = pd.DataFrame(papers)
                        df['published'] = pd.to_datetime(df['published'], errors='coerce')
                        df = df.dropna(subset=['published'])
                        
                        if not df.empty:
                            # 按月份分组
                            df['year_month'] = df['published'].dt.to_period('M')
                            monthly_counts = df.groupby('year_month').size()
                            
                            # 绘制折线
                            plt.plot(monthly_counts.index.astype(str), monthly_counts.values, 
                                   marker='o', linewidth=2, label=f'分类: {category}')
            
            # 处理主题数据
            for i, topic in enumerate(top_topics):
                if topic in topic_papers:
                    papers = topic_papers[topic]
                    if papers:
                        # 按时间统计
                        df = pd.DataFrame(papers)
                        df['published'] = pd.to_datetime(df['published'], errors='coerce')
                        df = df.dropna(subset=['published'])
                        
                        if not df.empty:
                            # 按月份分组
                            df['year_month'] = df['published'].dt.to_period('M')
                            monthly_counts = df.groupby('year_month').size()
                            
                            # 绘制折线
                            plt.plot(monthly_counts.index.astype(str), monthly_counts.values, 
                                   marker='s', linewidth=2, label=f'主题: {topic}')
            
            # 设置图表属性
            plt.title('热点趋势分析 - 四条线对比图', fontsize=16, fontweight='bold')
            plt.xlabel('时间 (年月)', fontsize=12)
            plt.ylabel('论文数量', fontsize=12)
            plt.xticks(rotation=45)
            plt.grid(True, alpha=0.3)
            plt.legend(bbox_to_anchor=(1.05, 1), loc='upper left')
            plt.tight_layout()
            
            # 保存图片
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"trend_chart_{timestamp}.png"
            filepath = os.path.join(self.output_dir, filename)
            
            plt.savefig(filepath, dpi=300, bbox_inches='tight')
            plt.close()
            
            return filepath
            
        except Exception as e:
            print(f"趋势图创建失败: {str(e)}")
            return ""
    
    
    def save_analysis(self, analysis: Dict, output_prefix: str = "trend_analysis") -> str:
        """保存分析结果"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{output_prefix}_{timestamp}.json"
        filepath = os.path.join(self.output_dir, filename)
        
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(analysis, f, indent=2, ensure_ascii=False, default=str)
            return filepath
        except Exception as e:
            print(f"保存分析结果失败: {str(e)}")
            return ""

