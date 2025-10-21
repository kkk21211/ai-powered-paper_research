"""
研究方向推荐模块 - 跨领域研究方向推荐
"""
import json
import os
import subprocess
from typing import List, Dict
from datetime import datetime

class ResearchDirectionRecommender:
    """研究方向推荐器"""
    
    def __init__(self):
        self.output_dir = "output/research_directions"
        os.makedirs(self.output_dir, exist_ok=True)
    
    def recommend_research_directions(self, search_query: str, papers: List[Dict]) -> Dict:
        """推荐研究方向"""
        if not papers:
            return {}
        
        try:
            # 1. 提取热门分类
            hot_categories = self._extract_hot_categories(papers)
            
            # 2. 使用大模型分析研究方向
            research_directions = self._ai_analyze_research_directions(search_query, hot_categories)
            
            return {
                "search_query": search_query,
                "hot_categories": hot_categories,
                "research_directions": research_directions,
                "generated_at": datetime.now().isoformat()
            }
            
        except Exception as e:
            print(f"研究方向推荐失败: {str(e)}")
            return {"error": str(e)}
    
    def _extract_hot_categories(self, papers: List[Dict]) -> List[Dict]:
        """提取热门分类"""
        if not papers:
            return []
        
        # 统计分类频率
        category_counts = {}
        for paper in papers:
            categories = paper.get('categories', [])
            for category in categories:
                category_counts[category] = category_counts.get(category, 0) + 1
        
        # 按频率排序，返回前5个
        sorted_categories = sorted(category_counts.items(), key=lambda x: x[1], reverse=True)
        
        return [
            {
                "category": category,
                "frequency": count,
                "percentage": round(count / len(papers) * 100, 1)
            }
            for category, count in sorted_categories[:5]
        ]
    
    def _ai_analyze_research_directions(self, search_query: str, hot_categories: List[Dict]) -> List[Dict]:
        """使用AI分析研究方向"""
        try:
            # 构建智能提示词
            categories_text = "\n".join([f"- {cat['category']} (出现{cat['frequency']}次, {cat['percentage']}%)" 
                                       for cat in hot_categories])
            
            prompt = f"""
基于搜索主题"{search_query}"和以下热门分类，请推荐3-5个具体的跨领域研究方向：

热门分类：
{categories_text}

请为每个研究方向提供：
1. 研究方向名称（要具体，如"AI+医疗"、"机器学习+金融"等）
2. 结合方式（具体说明如何结合）
3. 推荐理由（基于领域热度和实际应用价值）
4. 潜在应用（具体的应用场景）
5. 研究挑战（实际的技术挑战）

返回JSON格式，包含directions数组。
"""
            
            # 调用大模型
            result = self._call_ai_model(prompt)
            if result and len(result) > 0:
                return result
            else:
                return self._get_simple_fallback(search_query, hot_categories)
            
        except Exception as e:
            print(f"AI分析失败: {str(e)}")
            return self._get_simple_fallback(search_query, hot_categories)
    
    def _call_ai_model(self, prompt: str) -> List[Dict]:
        """调用AI模型分析研究方向"""
        try:
            # 尝试使用ollama，减少超时时间
            cmd = ['ollama', 'run', 'llama3', prompt]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=20)  # 减少超时时间
            
            if result.returncode == 0:
                response = result.stdout.strip()
                print(f"AI原始响应: {response[:200]}...")  # 调试信息
                try:
                    import json
                    import re
                    # 提取JSON部分
                    json_match = re.search(r'\{.*\}', response, re.DOTALL)
                    if json_match:
                        json_str = json_match.group()
                        parsed = json.loads(json_str)
                        print(f"解析的JSON: {parsed}")  # 调试信息
                        return parsed.get('directions', [])
                    else:
                        print("未找到JSON格式")  # 调试信息
                        return []
                except Exception as parse_error:
                    print(f"JSON解析失败: {parse_error}")  # 调试信息
                    return []
            else:
                print(f"AI调用失败，返回码: {result.returncode}")  # 调试信息
                return []
                
        except Exception as e:
            print(f"调用AI模型失败: {str(e)}")
            return []
    
    def _get_simple_fallback(self, search_query: str, hot_categories: List[Dict]) -> List[Dict]:
        """简化的备用策略 - 基于热门分类生成"""
        if not hot_categories:
            return []
        
        # 定义具体的跨领域研究方向映射
        domain_mapping = {
            'cs.LG': {'name': 'AI+机器学习', 'applications': ['智能医疗诊断', '金融风控', '自动驾驶'], 'challenges': ['数据隐私保护', '模型可解释性', '实时性要求']},
            'cs.CV': {'name': 'AI+计算机视觉', 'applications': ['医学影像分析', '安防监控', '工业质检'], 'challenges': ['图像质量差异', '实时处理', '多模态融合']},
            'cs.CL': {'name': 'AI+自然语言处理', 'applications': ['智能客服', '医疗文本分析', '法律文档处理'], 'challenges': ['多语言理解', '上下文建模', '知识图谱构建']},
            'cs.RO': {'name': 'AI+机器人学', 'applications': ['医疗手术机器人', '工业自动化', '服务机器人'], 'challenges': ['精确控制', '人机交互', '安全可靠性']},
            'cs.AI': {'name': 'AI+人工智能', 'applications': ['智能决策系统', '预测分析', '自动化流程'], 'challenges': ['算法优化', '计算资源', '伦理考量']},
            'math.IT': {'name': 'AI+信息论', 'applications': ['数据压缩', '通信优化', '密码学'], 'challenges': ['理论建模', '算法复杂度', '实际应用']},
            'stat.ML': {'name': 'AI+统计学习', 'applications': ['生物信息学', '金融建模', '社会科学'], 'challenges': ['数据质量', '模型选择', '统计推断']}
        }
        
        # 基于热门分类生成具体研究方向
        directions = []
        for category in hot_categories[:3]:  # 取前3个分类
            category_name = category['category']
            if category_name in domain_mapping:
                domain_info = domain_mapping[category_name]
                direction_name = f"{search_query}+{domain_info['name']}"
                directions.append({
                    "direction_name": direction_name,
                    "combination": f"{search_query}与{domain_info['name']}的深度融合",
                    "reasoning": f"基于{category_name}领域的高热度({category['percentage']}%)和{search_query}的广泛应用，这是一个极具潜力的跨领域研究方向",
                    "applications": domain_info['applications'],
                    "challenges": domain_info['challenges']
                })
            else:
                # 通用跨领域研究方向
                direction_name = f"{search_query}+{category_name}"
                directions.append({
                    "direction_name": direction_name,
                    "combination": f"{search_query}与{category_name}领域的创新结合",
                    "reasoning": f"基于{category_name}领域的热度({category['percentage']}%)，结合{search_query}的技术优势，形成新的研究增长点",
                    "applications": ["跨领域创新", "技术融合", "新兴应用"],
                    "challenges": ["跨学科合作", "技术整合", "应用验证"]
                })
        
        return directions
    
    
    def save_directions(self, directions: Dict, output_prefix: str = "research_directions") -> str:
        """保存研究方向"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{output_prefix}_{timestamp}.json"
        filepath = os.path.join(self.output_dir, filename)
        
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(directions, f, indent=2, ensure_ascii=False, default=str)
            return filepath
        except Exception as e:
            print(f"保存研究方向失败: {str(e)}")
            return ""
