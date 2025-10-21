"""
推荐论文模块 - 智能论文推荐
"""
import json
import os
from typing import List, Dict
from datetime import datetime
import requests
import re

class PaperRecommender:
    """论文推荐器"""

    def __init__(self):
        self.output_dir = "output/recommendations"
        os.makedirs(self.output_dir, exist_ok=True)

    def recommend_papers(self, search_query: str, papers: List[Dict]) -> Dict:
        """推荐相关论文"""
        if not papers:
            return {}
        
        try:
            # 1. 多角度搜索
            search_angles = self.universal_multi_angle_search(search_query, papers)
            
            # 2. 综合评分
            scored_papers = self.calculate_comprehensive_scores(search_angles, search_query)
            
            # 3. 排序并推荐前3个
            top_recommendations = self.get_top_recommendations(scored_papers, limit=3)
            
            return {
                "search_query": search_query,
                "recommendations": top_recommendations,
                "total_found": len(scored_papers),
                "generated_at": datetime.now().isoformat()
            }
            
        except Exception as e:
            print(f"论文推荐失败: {str(e)}")
            return {"error": str(e)}
    
    def universal_multi_angle_search(self, search_query: str, papers: List[Dict]) -> Dict:
        """通用的多角度搜索"""
        
        # 1. 主题角度搜索 (30篇) - 基于分类
        theme_papers = self.search_by_theme_categories(papers, limit=30)
        
        # 2. 作者角度搜索 (10篇) - 基于作者网络
        author_papers = self.search_by_author_network(papers, limit=10)
        
        # 3. 搜索词扩展 (5篇) - 基于原始搜索词
        query_papers = self.search_by_query_expansion(search_query, limit=5)
        
        return {
            'theme_papers': theme_papers,
            'author_papers': author_papers,
            'query_papers': query_papers
        }
    
    def search_by_theme_categories(self, papers: List[Dict], limit: int = 30) -> List[Dict]:
        """基于主题分类搜索"""
        try:
            # 提取主要主题分类
            main_categories = self.extract_main_categories(papers)
            
            # 搜索相关主题的论文
            related_papers = []
            for i, category in enumerate(main_categories[:3]):  # 限制主题数量
                # 使用ArXiv API按分类搜索
                # 第一个主题搜15篇，第二个10篇，第三个5篇
                if i == 0:
                    category_papers = self.search_arxiv_by_category(category, limit=15)
                elif i == 1:
                    category_papers = self.search_arxiv_by_category(category, limit=10)
                else:
                    category_papers = self.search_arxiv_by_category(category, limit=5)
                related_papers.extend(category_papers)
            
            return related_papers[:limit]
        except Exception as e:
            print(f"主题搜索失败: {str(e)}")
            return []
    
    def search_by_author_network(self, papers: List[Dict], limit: int = 10) -> List[Dict]:
        """基于作者网络搜索"""
        try:
            # 提取所有作者
            all_authors = []
            for paper in papers:
                all_authors.extend(paper.get('authors', []))
            
            # 统计作者出现次数并获取前两个最频繁的作者
            from collections import Counter
            author_counts = Counter(all_authors)
            top_authors = [author for author, count in author_counts.most_common(2)]
            
            author_papers = []
            
            for author in top_authors:
                # 使用ArXiv API按作者搜索，每个作者5篇
                author_works = self.search_arxiv_by_author(author, limit=5)
                author_papers.extend(author_works)
            
            return author_papers[:limit]
        except Exception as e:
            print(f"作者搜索失败: {str(e)}")
            return []
    
    def search_by_query_expansion(self, search_query: str, limit: int = 15) -> List[Dict]:
        """基于搜索词扩展搜索"""
        try:
            # 简单的搜索词扩展
            expanded_queries = self.simple_query_expansion(search_query)
            
            expanded_papers = []
            for query in expanded_queries[:3]:  # 限制查询数量
                # 使用ArXiv API按查询搜索
                query_papers = self.search_arxiv_by_query(query, limit=5)
                expanded_papers.extend(query_papers)
            
            return expanded_papers[:limit]
        except Exception as e:
            print(f"查询扩展搜索失败: {str(e)}")
            return []
        
    def simple_query_expansion(self, search_query: str) -> List[str]:
        """简单的搜索词扩展"""
        # 基于搜索词生成相关查询
        query_lower = search_query.lower()
        
        # 通用扩展策略
        expanded_queries = [search_query]
        
        # 添加相关词汇
        if len(search_query.split()) == 1:  # 单个词
            expanded_queries.append(search_query + ' algorithm')
            expanded_queries.append(search_query + ' method')
            expanded_queries.append(search_query + ' technique')
        else:  # 多个词
            # 提取关键词
            words = search_query.split()
            if len(words) >= 2:
                expanded_queries.append(words[0])  # 第一个词
                expanded_queries.append(words[-1])  # 最后一个词
        
        return expanded_queries[:3]  # 限制扩展数量
    
    def extract_main_categories(self, papers: List[Dict]) -> List[str]:
        """提取主要主题分类"""
        categories = []
        for paper in papers:
            paper_categories = paper.get('categories', [])
            categories.extend(paper_categories)
        
        # 统计频率并返回前3个
        from collections import Counter
        category_counts = Counter(categories)
        return [cat for cat, count in category_counts.most_common(3)]
    
    def search_arxiv_by_category(self, category: str, limit: int = 7) -> List[Dict]:
        """使用ArXiv API按分类搜索"""
        try:
            # 构建ArXiv API URL
            url = f"http://export.arxiv.org/api/query"
            params = {
                'search_query': f'cat:{category}',
                'start': 0,
                'max_results': limit,
                'sortBy': 'relevance',
                'sortOrder': 'descending'
            }
            
            response = requests.get(url, params=params, timeout=10)
            if response.status_code == 200:
                return self.parse_arxiv_xml(response.text)
            return []
        except Exception as e:
            print(f"ArXiv分类搜索失败: {str(e)}")
            return []
    
    def search_arxiv_by_author(self, author: str, limit: int = 2) -> List[Dict]:
        """使用ArXiv API按作者搜索"""
        try:
            # 构建ArXiv API URL
            url = f"http://export.arxiv.org/api/query"
            params = {
                'search_query': f'au:{author}',
                'start': 0,
                'max_results': limit,
                'sortBy': 'relevance',
                'sortOrder': 'descending'
            }
            
            response = requests.get(url, params=params, timeout=10)
            if response.status_code == 200:
                return self.parse_arxiv_xml(response.text)
            return []
        except Exception as e:
            print(f"ArXiv作者搜索失败: {str(e)}")
            return []
    
    def search_arxiv_by_query(self, query: str, limit: int = 5) -> List[Dict]:
        """使用ArXiv API按查询搜索"""
        try:
            # 构建ArXiv API URL
            url = f"http://export.arxiv.org/api/query"
            params = {
                'search_query': query,
                'start': 0,
                'max_results': limit,
                'sortBy': 'relevance',
                'sortOrder': 'descending'
            }
            
            response = requests.get(url, params=params, timeout=10)
            if response.status_code == 200:
                return self.parse_arxiv_xml(response.text)
            return []
        except Exception as e:
            print(f"ArXiv查询搜索失败: {str(e)}")
            return []
    
    def parse_arxiv_xml(self, xml_content: str) -> List[Dict]:
        """解析ArXiv XML响应"""
        try:
            papers = []
            # 简单的XML解析
            entries = re.findall(r'<entry>(.*?)</entry>', xml_content, re.DOTALL)
            
            for entry in entries:
                title_match = re.search(r'<title>(.*?)</title>', entry)
                author_matches = re.findall(r'<name>(.*?)</name>', entry)
                abstract_match = re.search(r'<summary>(.*?)</summary>', entry)
                published_match = re.search(r'<published>(.*?)</published>', entry)
                category_matches = re.findall(r'<category term="(.*?)"', entry)
                
                if title_match:
                    paper = {
                        'title': title_match.group(1).strip(),
                        'authors': [author.strip() for author in author_matches],
                        'abstract': abstract_match.group(1).strip() if abstract_match else '',
                        'published': published_match.group(1).strip() if published_match else '',
                        'categories': category_matches
                    }
                    papers.append(paper)
            
            return papers
        except Exception as e:
            print(f"XML解析失败: {str(e)}")
            return []
    
    def calculate_comprehensive_scores(self, search_angles: Dict, search_query: str) -> List[Dict]:
        """综合评分计算"""
        all_papers = []
        
        # 收集所有论文
        for angle_type, papers in search_angles.items():
            for paper in papers:
                if paper not in all_papers:  # 去重
                    all_papers.append(paper)
        
        # 为每个论文计算综合分数
        scored_papers = []
        for paper in all_papers:
            score_data = self.calculate_paper_score(paper, search_angles, search_query)
            scored_papers.append(score_data)
        
        return scored_papers
    
    def calculate_paper_score(self, paper: Dict, search_angles: Dict, search_query: str) -> Dict:
        """计算单个论文的综合分数"""
        
        # 基础分数
        theme_score = self.calculate_theme_similarity(paper, search_angles['theme_papers'])
        author_score = self.calculate_author_relevance(paper, search_angles['author_papers'])
        query_score = self.calculate_query_similarity(paper, search_angles['query_papers'])
        
        # 时间新鲜度分数
        time_score = self.calculate_freshness_score(paper.get('published', ''))
        
        # 权重分配
        weights = {
            'theme': 0.40,      # 主题相似度
            'author': 0.30,     # 作者相关性
            'query': 0.20,      # 查询相似度
            'time': 0.10        # 时间新鲜度
        }
        
        final_score = (
            theme_score * weights['theme'] +
            author_score * weights['author'] +
            query_score * weights['query'] +
            time_score * weights['time']
        )
        
        return {
            'paper': paper,
            'final_score': final_score,
            'theme_score': theme_score,
            'author_score': author_score,
            'query_score': query_score,
            'time_score': time_score
        }
    
    def calculate_theme_similarity(self, paper: Dict, theme_papers: List[Dict]) -> float:
        """计算主题相似度"""
        if not theme_papers:
            return 0.0
        
        paper_categories = set(paper.get('categories', []))
        if not paper_categories:
            return 0.0
        
        # 计算与主题论文的类别重叠度
        total_overlap = 0
        for theme_paper in theme_papers:
            theme_categories = set(theme_paper.get('categories', []))
            overlap = len(paper_categories.intersection(theme_categories))
            total_overlap += overlap
        
        return min(total_overlap / len(theme_papers), 1.0)
    
    def calculate_author_relevance(self, paper: Dict, author_papers: List[Dict]) -> float:
        """计算作者相关性"""
        if not author_papers:
            return 0.0
        
        paper_authors = set(paper.get('authors', []))
        if not paper_authors:
            return 0.0
        
        # 计算与作者论文的作者重叠度
        total_overlap = 0
        for author_paper in author_papers:
            author_paper_authors = set(author_paper.get('authors', []))
            overlap = len(paper_authors.intersection(author_paper_authors))
            total_overlap += overlap
        
        return min(total_overlap / len(author_papers), 1.0)
    
    def calculate_query_similarity(self, paper: Dict, query_papers: List[Dict]) -> float:
        """计算查询相似度"""
        if not query_papers:
            return 0.0
        
        paper_title = paper.get('title', '').lower()
        paper_abstract = paper.get('abstract', '').lower()
        
        # 计算与查询论文的文本相似度
        total_similarity = 0
        for query_paper in query_papers:
            query_title = query_paper.get('title', '').lower()
            query_abstract = query_paper.get('abstract', '').lower()
            
            # 简单的文本相似度计算
            title_similarity = self.calculate_text_similarity(paper_title, query_title)
            abstract_similarity = self.calculate_text_similarity(paper_abstract, query_abstract)
            
            total_similarity += (title_similarity + abstract_similarity) / 2
        
        return min(total_similarity / len(query_papers), 1.0)
    
    def calculate_text_similarity(self, text1: str, text2: str) -> float:
        """计算文本相似度"""
        if not text1 or not text2:
            return 0.0
        
        # 简单的词汇重叠度计算
        words1 = set(text1.split())
        words2 = set(text2.split())
        
        if not words1 or not words2:
            return 0.0
        
        intersection = len(words1.intersection(words2))
        union = len(words1.union(words2))
        
        return intersection / union if union > 0 else 0.0
    
    def calculate_freshness_score(self, published_date: str) -> float:
        """计算时间新鲜度分数"""
        if not published_date:
            return 0.0
        
        try:
            from datetime import datetime
            paper_date = datetime.fromisoformat(published_date.replace('Z', '+00:00'))
            current_date = datetime.now()
            
            # 计算天数差
            days_diff = (current_date - paper_date).days
            
            # 新鲜度分数：越新分数越高
            if days_diff <= 30:  # 1个月内
                return 1.0
            elif days_diff <= 90:  # 3个月内
                return 0.8
            elif days_diff <= 365:  # 1年内
                return 0.6
            elif days_diff <= 730:  # 2年内
                return 0.4
            else:  # 2年以上
                return 0.2
        except Exception:
            return 0.0
    
    def get_top_recommendations(self, scored_papers: List[Dict], limit: int = 3) -> List[Dict]:
        """获取前N个推荐"""
        # 按综合分数排序
        sorted_papers = sorted(scored_papers, key=lambda x: x['final_score'], reverse=True)
        
        # 返回前N个
        return sorted_papers[:limit]
    
    def save_recommendations(self, recommendations: Dict, output_prefix: str = "paper_recommendations") -> str:
        """保存推荐结果"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{output_prefix}_{timestamp}.json"
        filepath = os.path.join(self.output_dir, filename)
        
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(recommendations, f, indent=2, ensure_ascii=False, default=str)
            return filepath
        except Exception as e:
            print(f"保存推荐结果失败: {str(e)}")
            return ""

