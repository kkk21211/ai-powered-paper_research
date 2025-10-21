"""
学习路径模块 - 个性化学习路线生成
"""
import json
from typing import List, Dict
from datetime import datetime

class LearningPathGenerator:
    """学习路径生成器"""

    def __init__(self):
        pass

    def generate_path(self, search_query: str, papers: List[Dict] = None) -> Dict:
        """基于搜索主题生成学习路径"""
        
        # 1️⃣ 根据搜索主题生成学习阶段框架
        stages = self._get_dynamic_learning_path(search_query)
        
        # 2️⃣ 使用传递的papers或重新搜索
        if papers and len(papers) > 0:
            # 直接使用传递的papers
            all_papers = papers
        else:
            # 如果没有传递papers，则重新搜索
            all_papers = self._search_all_papers_once(search_query, len(stages))
        
        # 3️⃣ 将论文按序号分配给各个阶段
        for i, stage in enumerate(stages):
            if i < len(all_papers):
                stage["papers"] = [all_papers[i]]  # 每个阶段分配1篇论文
            else:
                stage["papers"] = []
        
        # 4️⃣ 输出结构化学习路径
        total_papers = sum(len(stage.get("papers", [])) for stage in stages)
        return {
            "search_query": search_query,
            "stages": stages,
            "total_papers": total_papers,
            "generated_at": datetime.now().isoformat()
        }

    # ---------------- 内部函数 ----------------


    def _get_dynamic_learning_path(self, search_query: str) -> List[Dict]:
        """基于AI动态生成学习路径"""
        # 1. 使用AI分析主题特征
        topic_analysis = self._ai_analyze_topic(search_query)
        
        # 2. 使用AI生成学习阶段
        stages = self._ai_generate_stages(search_query, topic_analysis)
        
        return stages

    def _ai_analyze_topic(self, search_query: str) -> Dict:
        """使用AI分析主题特征"""
        try:
            # 调用AI分析主题
            prompt = f"""
请分析以下学习主题的特征，并返回JSON格式的分析结果：

主题: {search_query}

请分析：
1. 领域类型 (computer_science, mathematics, engineering, science, arts, business, general)
2. 复杂度等级 (1-5，1=入门，5=专家级)
3. 技术特征强度 (0-5，0=纯理论，5=高度技术性)
4. 理论特征强度 (0-5，0=纯应用，5=高度理论性) 
5. 应用特征强度 (0-5，0=纯理论，5=高度应用性)
6. 前沿特征强度 (0-5，0=经典内容，5=最前沿研究)
7. 建议学习阶段数量 (3-5)

返回格式：
{{
    "domain_type": "computer_science",
    "complexity_level": 4,
    "technical_intensity": 4,
    "theoretical_intensity": 2,
    "applied_intensity": 3,
    "cutting_edge_intensity": 3,
    "suggested_stages": 4
}}
"""

            # 调用AI API
            ai_response = self._call_ai_for_analysis(prompt)
            return ai_response
            
        except Exception as e:
            print(f"AI分析失败，使用备用方案: {e}")
            # 备用方案：使用简单的关键词分析
            return self._fallback_analyze_topic(search_query)

    def _ai_generate_stages(self, search_query: str, analysis: Dict) -> List[Dict]:
        """使用AI生成学习阶段"""
        try:
            num_stages = analysis.get("suggested_stages", 4)
            
            prompt = f"""
基于以下主题和分析结果，生成个性化的学习路径：

主题: {search_query}，
领域: {analysis.get('domain_type', 'general')}
复杂度: {analysis.get('complexity_level', 3)}
阶段数: {num_stages}

请为每个学习阶段生成：
1. 阶段标题（简洁专业）
2. 阶段描述（详细说明学习内容）
3. 学习目标（3个具体目标）

返回JSON格式：
{{
    "stages": [
        {{
            "stage": 1,
            "title": "阶段标题",
            "description": "阶段描述",
            "goals": ["目标1", "目标2", "目标3"],
            "papers": []
        }}
    ]
}}
"""

            # 调用AI生成学习路径
            ai_response = self._call_ai_for_generation(prompt)
            return ai_response.get("stages", [])
            
        except Exception as e:
            print(f"AI生成失败，使用备用方案: {e}")
            # 备用方案：使用模板生成
            return self._fallback_generate_stages(search_query, analysis)

    def _call_ai_for_analysis(self, prompt: str) -> Dict:
        """调用AI进行主题分析"""
        try:
            import requests
            
            # 使用Ollama API，减少超时时间
            response = requests.post('http://localhost:11434/api/generate', 
                json={
                    'model': 'llama3',
                    'prompt': prompt,
                    'stream': False
                }, 
                timeout=15  # 减少超时时间
            )
            
            if response.status_code == 200:
                result = response.json()
                ai_text = result.get('response', '')
                
                # 解析AI返回的JSON
                import json
                import re
                
                # 提取JSON部分
                json_match = re.search(r'\{.*\}', ai_text, re.DOTALL)
                if json_match:
                    json_str = json_match.group()
                    return json.loads(json_str)
            
            return self._fallback_analyze_topic("")
            
        except Exception as e:
            print(f"AI调用失败: {e}")
            return self._fallback_analyze_topic("")

    def _call_ai_for_generation(self, prompt: str) -> Dict:
        """调用AI生成学习路径"""
        try:
            import requests
            
            # 使用Ollama API
            response = requests.post('http://localhost:11434/api/generate', 
                json={
                    'model': 'llama3',
                    'prompt': prompt,
                    'stream': False
                }, 
                timeout=60
            )
            
            if response.status_code == 200:
                result = response.json()
                ai_text = result.get('response', '')
                
                # 解析AI返回的JSON
                import json
                import re
                
                # 提取JSON部分
                json_match = re.search(r'\{.*\}', ai_text, re.DOTALL)
                if json_match:
                    json_str = json_match.group()
                    return json.loads(json_str)
            
            return {"stages": []}
            
        except Exception as e:
            print(f"AI生成失败: {e}")
            return {"stages": []}

    def _fallback_analyze_topic(self, search_query: str) -> Dict:
        """备用分析方案"""
        return {
            "domain_type": "general",
            "complexity_level": 3,
            "technical_intensity": 2,
            "theoretical_intensity": 2,
            "applied_intensity": 3,
            "cutting_edge_intensity": 1,
            "suggested_stages": 4
        }

    def _fallback_generate_stages(self, search_query: str, analysis: Dict) -> List[Dict]:
        """备用生成方案"""
        num_stages = analysis.get("suggested_stages", 4)
        stages = []
        
        for i in range(num_stages):
            stage = {
                "stage": i + 1,
                "title": f"{search_query}学习阶段{i+1}",
                "description": f"深入学习{search_query}的相关内容",
                "goals": [
                    f"掌握{search_query}的基础知识",
                    f"理解{search_query}的核心概念", 
                    f"应用{search_query}解决实际问题"
                ],
                "papers": []
            }
            stages.append(stage)
        
        return stages


    def _search_all_papers_once(self, search_query: str, num_stages: int) -> List[Dict]:
        """一次性搜索所有论文"""
        try:
            from core.a_research import ArXivClient
            
            # 一次性搜索足够数量的论文
            client = ArXivClient()
            papers = client.search_papers(
                query=search_query,
                max_results=num_stages,  # 搜索与阶段数量相等的论文
                sort_by="relevance",  # 按相关度排序
                sort_order="descending"  # 修正排序顺序
            )
            
            return papers if papers else []
            
        except Exception as e:
            # 静默处理错误，不打印调试信息
            return []



