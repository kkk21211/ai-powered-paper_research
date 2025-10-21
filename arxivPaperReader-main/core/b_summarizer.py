import json
import os
import subprocess
from typing import List, Dict
from datetime import datetime

class AISummarizer:
    """AI智能摘要生成器"""
    
    def __init__(self):
        pass
    
    def generate_ai_summary(self, papers: List[Dict]) -> Dict:
        """生成AI智能摘要"""
        if not papers:
            return {}
        
        try:
            # 1. 使用llama3生成智能摘要
            ai_summaries = self._generate_llama3_summaries(papers)
            
            return {
                "summaries": ai_summaries,
                "generated_at": datetime.now().isoformat()
            }
            
        except Exception as e:
            print(f"AI摘要生成失败: {str(e)}")
            return {"error": str(e)}
    
    def _generate_llama3_summaries(self, papers: List[Dict]) -> List[Dict]:
        """使用llama3生成摘要"""
        summaries = []
        
        for i, paper in enumerate(papers[:5]):  # 限制处理前5篇论文
            try:
                title = paper.get('title', '')
                abstract = paper.get('abstract', '')
                
                # 构建提示词
                prompt = f"""
请为以下学术论文生成AI智能总结：

标题：{title}

摘要：{abstract}

请按照学术论文标准结构提供以下四个方面的分析：

1. 背景 (Background): 研究背景、问题现状、研究动机
2. 方法论 (Methodology): 研究方法、技术路线、实验设计
3. 成功 (Success): 实验结果、性能表现、成功案例
4. 贡献 (Contribution): 理论贡献、实践价值、创新点

请严格按照以下JSON格式返回，不要添加任何其他文字：

{{
  "background": "研究背景分析内容",
  "methodology": "方法论分析内容", 
  "success": "成功案例分析内容",
  "contribution": "贡献分析内容"
}}
"""
                
                # 调用llama3
                summary = self._call_llama3_for_summary(prompt)
                if summary:
                    summaries.append({
                        "paper_id": i,
                        "title": title,
                        "ai_summary": summary
                    })
                    
            except Exception as e:
                print(f"处理论文 {i} 失败: {str(e)}")
                continue
        
        return summaries
    
    def _call_llama3_for_summary(self, prompt: str) -> Dict:
        """调用llama3生成摘要"""
        try:
            # 首先尝试使用ollama API
            try:
                import requests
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
                    summary_text = result.get('response', '')
                    
                    # 尝试解析JSON响应
                    try:
                        # 查找JSON部分
                        json_start = summary_text.find('{')
                        json_end = summary_text.rfind('}') + 1
                        if json_start != -1 and json_end != -1:
                            json_str = summary_text[json_start:json_end]
                            parsed_json = json.loads(json_str)
                            # 直接返回解析后的JSON，而不是包装在raw_summary中
                            return parsed_json
                    except:
                        pass
                    
                    # 如果JSON解析失败，返回文本响应
                    return {"raw_summary": summary_text}
                    
            except Exception as api_error:
                print(f"Ollama API调用失败: {str(api_error)}")
            
            # 备用方案：直接调用ollama命令
            cmd = ['ollama', 'run', 'llama3', prompt]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            
            if result.returncode == 0:
                response = result.stdout.strip()
                # 尝试解析JSON
                try:
                    import json
                    return json.loads(response)
                except:
                    return {"raw_summary": response}
            else:
                return self._get_fallback_summary()
                
        except Exception as e:
            print(f"调用llama3失败: {str(e)}")
            return self._get_fallback_summary()
    
    def _get_fallback_summary(self) -> Dict:
        """备用摘要"""
        return {
            "background": "研究背景分析 - 问题现状和研究动机",
            "methodology": "方法论概述 - 研究方法和技术路线",
            "success": "成功案例分析 - 实验结果和性能表现",
            "contribution": "贡献分析 - 理论贡献和实践价值"
        }
    
