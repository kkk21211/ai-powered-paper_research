"""
ArXiv论文搜索客户端 - 从ArXiv API获取学术论文
"""
import requests
import json
from typing import List, Dict
from datetime import datetime

class ArXivClient:
    """ArXiv API客户端"""
    
    def __init__(self):
        self.base_url = "http://export.arxiv.org/api/query"

        
    def search_papers(self, query: str, max_results: int, days_back: int = 30, sort_by: str = 'relevance', sort_order: str = 'descending') -> List[Dict]:
        """搜索ArXiv论文"""
        
        # 输入验证
        if not query or not query.strip():
            print("❌ 错误: 搜索查询不能为空")
            return []
        
        if not isinstance(max_results, int) or max_results <= 0:
            print("❌ 错误: 论文数量必须是正整数")
            return []
        
        if max_results > 50:
            print("❌ 错误: 论文数量不能超过50篇")
            return []
        
        if sort_by not in ['relevance', 'lastUpdatedDate', 'submittedDate']:
            print("❌ 错误: 排序方式无效")
            return []
        
        if sort_order not in ['ascending', 'descending']:
            print("❌ 错误: 排序顺序无效")
            return []
        
        try:
            # 构建搜索参数
            params = {
                'search_query': f'all:{query}',
                'start': 0,
                'max_results': max_results,
                'sortBy': sort_by,
                'sortOrder': sort_order
            }
            
            # 发送请求
            response = requests.get(self.base_url, params=params, timeout=30)
            response.raise_for_status()
            
            # 解析XML响应
            papers = self._parse_arxiv_response(response.text)
            
            return papers
            
        except requests.exceptions.Timeout:
            print("❌ 搜索超时，请检查网络连接")
            return []
        except requests.exceptions.ConnectionError:
            print("❌ 网络连接失败，请检查网络")
            return []
        except requests.exceptions.HTTPError as e:
            print(f"❌ HTTP错误: {e}")
            return []
        except Exception as e:
            print(f"❌ 搜索论文失败: {str(e)}")
            return []
    
    def _parse_arxiv_response(self, xml_content: str) -> List[Dict]:
        """解析ArXiv XML响应"""
        papers = []
        
        try:
            # 简单的XML解析（实际项目中建议使用xml.etree.ElementTree）
            import re
            
            # 提取每个entry
            entries = re.findall(r'<entry>(.*?)</entry>', xml_content, re.DOTALL)
            
            for entry in entries:
                paper = self._parse_entry(entry)
                if paper:
                    papers.append(paper)
                    
        except Exception as e:
            print(f"解析ArXiv响应失败: {str(e)}")
            
        return papers
    
    def _parse_entry(self, entry_xml: str) -> Dict:
        """解析单个论文条目"""
        try:
            import re
            
            # 提取标题
            title_match = re.search(r'<title>(.*?)</title>', entry_xml, re.DOTALL)
            title = title_match.group(1).strip() if title_match else "未知标题"
            
            # 提取摘要
            summary_match = re.search(r'<summary>(.*?)</summary>', entry_xml, re.DOTALL)
            abstract = summary_match.group(1).strip() if summary_match else "无摘要"
            
            # 提取作者
            authors = []
            author_matches = re.findall(r'<name>(.*?)</name>', entry_xml)
            authors = [author.strip() for author in author_matches]
            
            # 提取发表日期
            published_match = re.search(r'<published>(.*?)</published>', entry_xml)
            published = published_match.group(1) if published_match else datetime.now().isoformat()
            
            # 提取分类
            categories = []
            category_matches = re.findall(r'<category term="(.*?)"', entry_xml)
            categories = category_matches
            
            # 提取链接
            pdf_url = ""
            abs_url = ""
            link_matches = re.findall(r'<link href="(.*?)" rel="(.*?)"', entry_xml)
            for link, rel in link_matches:
                if rel == "related" and "pdf" in link:
                    pdf_url = link
                elif rel == "alternate":
                    abs_url = link
            
            return {
                "title": title,
                "abstract": abstract,
                "authors": authors,
                "published": published,
                "categories": categories,
                "pdf_url": pdf_url,
                "entry_id": abs_url,
                "source": "arxiv"
            }
            
        except Exception as e:
            print(f"解析论文条目失败: {str(e)}")
            return None