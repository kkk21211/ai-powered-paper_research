const express = require('express');
const { spawn } = require('child_process');
const path = require('path');
const fs = require('fs');

const app = express();
const PORT = process.env.PORT || 3000;

// 通用的Python脚本生成函数
function createPythonScript(moduleName, className, methodName, params) {
    return `
import sys
import json
import os
sys.path.insert(0, os.getcwd())
from ${moduleName} import ${className}

try:
    instance = ${className}()
    result = instance.${methodName}(${params})
    print(json.dumps(result, ensure_ascii=False, default=str))
except Exception as e:
    print(json.dumps({"error": str(e)}, ensure_ascii=False))
`;
}

// 中间件
app.use(express.json());
app.use(express.static('frontend'));
app.use('/output', express.static('output'));

// 搜索论文API端点
app.post('/api/search-papers', async (req, res) => {
    const { query, maxResults, daysBack, sortBy, sortOrder } = req.body;
    
    // 校验必需参数
    if (!query) {
        return res.status(400).json({ 
            success: false, 
            error: '缺少搜索查询参数' 
        });
    }
    
    if (!maxResults || maxResults <= 0) {
        return res.status(400).json({ 
            success: false, 
            error: '缺少或无效的论文数量参数' 
        });
    }
    
    if (!sortBy || !['relevance', 'submittedDate', 'lastUpdatedDate'].includes(sortBy)) {
        return res.status(400).json({ 
            success: false, 
            error: '无效的排序方式参数' 
        });
    }
    
    if (!sortOrder || !['ascending', 'descending'].includes(sortOrder)) {
        return res.status(400).json({ 
            success: false, 
            error: '无效的排序顺序参数' 
        });
    }
    
    console.log(`搜索论文: ${query}, 数量: ${maxResults}`);
    
    try {
        // 直接调用Python函数
        const { spawn } = require('child_process');
        
        // 使用通用函数创建Python脚本
        const pythonScript = createPythonScript(
            'core.a_research', 
            'ArXivClient', 
            'search_papers',
            `"${query}", max_results=${maxResults}, sort_by="${sortBy}", sort_order="${sortOrder}"`
        );

        const pythonProcess = spawn('python3', ['-c', pythonScript], {
            cwd: __dirname,
            env: { ...process.env }
        });

        let pythonOutput = '';
        let pythonError = '';

        pythonProcess.stdout.on('data', (data) => {
            pythonOutput += data.toString();
        });

        pythonProcess.stderr.on('data', (data) => {
            pythonError += data.toString();
            console.error(`Python错误: ${data.toString().trim()}`);
        });

        pythonProcess.on('close', (code) => {
            if (code === 0) {
                try {
                    const papers = JSON.parse(pythonOutput);
                    if (papers.error) {
                        res.status(500).json({ 
                            success: false, 
                            error: papers.error 
                        });
                    } else {
                        res.json({ 
                            success: true, 
                            message: `找到 ${papers.length} 篇论文`,
                            papers: papers
                        });
                    }
                } catch (parseError) {
                    console.error('解析Python输出失败:', parseError);
                    res.status(500).json({ 
                        success: false, 
                        error: '解析论文数据失败', 
                        python_output: pythonOutput, 
                        python_error: pythonError
                    });
                }
            } else {
                console.error(`Python进程退出，代码: ${code}`);
                res.status(500).json({ 
                    success: false, 
                    error: '搜索论文失败', 
                    details: pythonError || '未知错误' 
                });
            }
        });

        pythonProcess.on('error', (err) => {
            console.error('启动Python进程失败:', err);
            res.status(500).json({ success: false, error: '启动Python进程失败', details: err.message });
        });

    } catch (err) {
        console.error('搜索论文时出错:', err);
        res.status(500).json({ success: false, error: err.message });
    }
});

// 生成AI总结API端点
app.post('/api/generate-summaries', async (req, res) => {
    const { papers } = req.body;
    
    if (!papers || papers.length === 0) {
        return res.status(400).json({ 
            success: false, 
            error: '缺少论文数据' 
        });
    }
    
    console.log(`生成AI总结: ${papers.length} 篇论文`);
    
    try {
        // 直接调用Python函数
        const { spawn } = require('child_process');
        
        // 创建Python脚本内容
        const pythonScript = `
import sys
import json
sys.path.append('.')
from core.b_summarizer import AISummarizer

try:
    summarizer = AISummarizer()
    result = summarizer.generate_ai_summary(${JSON.stringify(papers)})
    print(json.dumps(result, ensure_ascii=False, default=str))
except Exception as e:
    print(json.dumps({"error": str(e)}, ensure_ascii=False))
`;

        const pythonProcess = spawn('python3', ['-c', pythonScript], {
            cwd: __dirname,
            env: { ...process.env }
        });

        let pythonOutput = '';
        let pythonError = '';

        pythonProcess.stdout.on('data', (data) => {
            pythonOutput += data.toString();
            console.log(`Python输出: ${data.toString().trim()}`);
        });

        pythonProcess.stderr.on('data', (data) => {
            pythonError += data.toString();
            console.error(`Python错误: ${data.toString().trim()}`);
        });

        pythonProcess.on('close', (code) => {
            if (code === 0) {
                try {
                    const result = JSON.parse(pythonOutput);
                    if (result.error) {
                        res.status(500).json({ 
                            success: false, 
                            error: result.error 
                        });
                    } else {
                        res.json({ 
                            success: true, 
                            message: `生成 ${result.summaries?.length || 0} 篇AI总结`,
                            summaries: result.summaries || []
                        });
                    }
                } catch (parseError) {
                    console.error('解析Python输出失败:', parseError);
                    res.status(500).json({ 
                        success: false, 
                        error: '解析AI总结数据失败', 
                        python_output: pythonOutput, 
                        python_error: pythonError
                    });
                }
            } else {
                console.error(`Python进程退出，代码: ${code}`);
                res.status(500).json({ 
                    success: false, 
                    error: '生成AI总结失败', 
                    details: pythonError || '未知错误' 
                });
            }
        });

        pythonProcess.on('error', (err) => {
            console.error('启动Python进程失败:', err);
            res.status(500).json({ success: false, error: '启动Python进程失败', details: err.message });
        });

    } catch (err) {
        console.error('生成AI总结时出错:', err);
        res.status(500).json({ success: false, error: err.message });
    }
});

// 生成学习路径API端点
app.post('/api/learning-path', async (req, res) => {
    const { query, papers } = req.body;
    
    if (!query) {
        return res.status(400).json({ 
            success: false, 
            error: '缺少搜索主题' 
        });
    }
    
    console.log(`生成学习路径: ${query}, 论文数量: ${papers ? papers.length : 0}`);
    
    try {
        // 直接调用Python函数
        const { spawn } = require('child_process');
        
        // 使用通用函数创建Python脚本
        const pythonScript = createPythonScript(
            'core.c_path', 
            'LearningPathGenerator', 
            'generate_path',
            `"${query}", ${JSON.stringify(papers || [])}`
        );

        const pythonProcess = spawn('python3', ['-c', pythonScript], {
            cwd: __dirname,
            env: { ...process.env }
        });

        let pythonOutput = '';
        let pythonError = '';

        pythonProcess.stdout.on('data', (data) => {
            pythonOutput += data.toString();
            console.log(`Python输出: ${data.toString().trim()}`);
        });

        pythonProcess.stderr.on('data', (data) => {
            pythonError += data.toString();
            console.error(`Python错误: ${data.toString().trim()}`);
        });

        pythonProcess.on('close', (code) => {
            if (code === 0) {
                try {
                    const result = JSON.parse(pythonOutput);
                    res.json({ 
                        success: true, 
                        message: '学习路径生成成功',
                        data: result
                    });
                } catch (parseError) {
                    console.error('解析Python输出失败:', parseError);
                    // 尝试从输出中提取JSON部分
                    try {
                        const jsonMatch = pythonOutput.match(/\{[\s\S]*\}/);
                        if (jsonMatch) {
                            const result = JSON.parse(jsonMatch[0]);
                            res.json({ 
                                success: true, 
                                message: '学习路径生成成功',
                                data: result
                            });
                        } else {
                            res.status(500).json({ 
                                success: false, 
                                error: '解析学习路径数据失败', 
                                python_output: pythonOutput, 
                                python_error: pythonError
                            });
                        }
                    } catch (extractError) {
                        res.status(500).json({ 
                            success: false, 
                            error: '解析学习路径数据失败', 
                            python_output: pythonOutput, 
                            python_error: pythonError
                        });
                    }
                }
            } else {
                console.error(`Python进程退出，代码: ${code}`);
                res.status(500).json({ 
                    success: false, 
                    error: '生成学习路径失败', 
                    details: pythonError || '未知错误' 
                });
            }
        });

        pythonProcess.on('error', (err) => {
            console.error('启动Python进程失败:', err);
            res.status(500).json({ success: false, error: '启动Python进程失败', details: err.message });
        });

    } catch (err) {
        console.error('生成学习路径时出错:', err);
        res.status(500).json({ success: false, error: err.message });
    }
});

// 智能论文推荐API端点
app.post('/api/recommendations', async (req, res) => {
    const { papers, query } = req.body;
    
    if (!papers || papers.length === 0) {
        return res.status(400).json({ 
            success: false, 
            error: '缺少论文数据' 
        });
    }
    
    console.log(`生成论文推荐: ${papers.length} 篇论文`);
    
    try {
        // 直接调用Python函数
        const { spawn } = require('child_process');
        
        // 使用通用函数创建Python脚本
        const pythonScript = createPythonScript(
            'core.d_recom', 
            'PaperRecommender', 
            'recommend_papers',
            `"${query}", ${JSON.stringify(papers)}`
        );

        const pythonProcess = spawn('python3', ['-c', pythonScript], {
            cwd: __dirname,
            env: { ...process.env }
        });

        let pythonOutput = '';
        let pythonError = '';

        pythonProcess.stdout.on('data', (data) => {
            pythonOutput += data.toString();
        });

        pythonProcess.stderr.on('data', (data) => {
            pythonError += data.toString();
            console.error(`Python错误: ${data.toString().trim()}`);
        });

        pythonProcess.on('close', (code) => {
            if (code === 0) {
                try {
                    const result = JSON.parse(pythonOutput);
                    if (result.error) {
                        res.status(500).json({ 
                            success: false, 
                            error: result.error 
                        });
                    } else {
                        res.json({ 
                            success: true, 
                            message: '论文推荐生成成功',
                            data: result
                        });
                    }
                } catch (parseError) {
                    console.error('解析Python输出失败:', parseError);
                    res.status(500).json({ 
                        success: false, 
                        error: '解析推荐数据失败', 
                        python_output: pythonOutput, 
                        python_error: pythonError
                    });
                }
            } else {
                console.error(`Python进程退出，代码: ${code}`);
                res.status(500).json({ 
                    success: false, 
                    error: '生成论文推荐失败', 
                    details: pythonError || '未知错误' 
                });
            }
        });

        pythonProcess.on('error', (err) => {
            console.error('启动Python进程失败:', err);
            res.status(500).json({ success: false, error: '启动Python进程失败', details: err.message });
        });

    } catch (err) {
        console.error('生成论文推荐时出错:', err);
        res.status(500).json({ success: false, error: err.message });
    }
});

// 研究方向分析API端点
app.post('/api/research-directions', async (req, res) => {
    const { papers, query } = req.body;
    
    if (!papers || papers.length === 0) {
        return res.status(400).json({ 
            success: false, 
            error: '缺少论文数据' 
        });
    }
    
    console.log(`分析研究方向: ${papers.length} 篇论文`);
    
    try {
        // 直接调用Python函数
        const { spawn } = require('child_process');
        
        // 使用通用函数创建Python脚本
        const pythonScript = createPythonScript(
            'core.e_fields', 
            'ResearchDirectionRecommender', 
            'recommend_research_directions',
            `"${query}", ${JSON.stringify(papers)}`
        );

        const pythonProcess = spawn('python3', ['-c', pythonScript], {
            cwd: __dirname,
            env: { ...process.env }
        });

        let pythonOutput = '';
        let pythonError = '';

        pythonProcess.stdout.on('data', (data) => {
            pythonOutput += data.toString();
        });

        pythonProcess.stderr.on('data', (data) => {
            pythonError += data.toString();
            console.error(`Python错误: ${data.toString().trim()}`);
        });

        pythonProcess.on('close', (code) => {
            if (code === 0) {
                try {
                    const result = JSON.parse(pythonOutput);
                    if (result.error) {
                        res.status(500).json({ 
                            success: false, 
                            error: result.error 
                        });
                    } else {
                        res.json({ 
                            success: true, 
                            message: '研究方向分析成功',
                            data: result
                        });
                    }
                } catch (parseError) {
                    console.error('解析Python输出失败:', parseError);
                    // 尝试从输出中提取JSON部分
                    try {
                        const jsonMatch = pythonOutput.match(/\{[\s\S]*\}/);
                        if (jsonMatch) {
                            const result = JSON.parse(jsonMatch[0]);
                            if (result.error) {
                                res.status(500).json({ 
                                    success: false, 
                                    error: result.error 
                                });
                            } else {
                                res.json({ 
                                    success: true, 
                                    message: '研究方向分析成功',
                                    data: result
                                });
                            }
                        } else {
                            res.status(500).json({ 
                                success: false, 
                                error: '解析研究方向数据失败', 
                                python_output: pythonOutput, 
                                python_error: pythonError
                            });
                        }
                    } catch (extractError) {
                        res.status(500).json({ 
                            success: false, 
                            error: '解析研究方向数据失败', 
                            python_output: pythonOutput, 
                            python_error: pythonError
                        });
                    }
                }
            } else {
                console.error(`Python进程退出，代码: ${code}`);
                res.status(500).json({ 
                    success: false, 
                    error: '分析研究方向失败', 
                    details: pythonError || '未知错误' 
                });
            }
        });

        pythonProcess.on('error', (err) => {
            console.error('启动Python进程失败:', err);
            res.status(500).json({ success: false, error: '启动Python进程失败', details: err.message });
        });

    } catch (err) {
        console.error('分析研究方向时出错:', err);
        res.status(500).json({ success: false, error: err.message });
    }
});

// 热点趋势分析API端点
app.post('/api/hot-trends', async (req, res) => {
    const { papers, query } = req.body;
    
    if (!papers || papers.length === 0) {
        return res.status(400).json({ 
            success: false, 
            error: '缺少论文数据' 
        });
    }
    
    console.log(`分析热点趋势: ${papers.length} 篇论文`);
    
    try {
        // 直接调用Python函数
        const { spawn } = require('child_process');
        
        // 使用通用函数创建Python脚本
        const pythonScript = createPythonScript(
            'core.f_hot', 
            'HotTrendAnalyzer', 
            'analyze_trends_and_visualize',
            `"${query}", ${JSON.stringify(papers)}`
        );

        const pythonProcess = spawn('python3', ['-c', pythonScript], {
            cwd: __dirname,
            env: { ...process.env }
        });

        let pythonOutput = '';
        let pythonError = '';

        pythonProcess.stdout.on('data', (data) => {
            pythonOutput += data.toString();
        });

        pythonProcess.stderr.on('data', (data) => {
            pythonError += data.toString();
            console.error(`Python错误: ${data.toString().trim()}`);
        });

        pythonProcess.on('close', (code) => {
            if (code === 0) {
                try {
                    const result = JSON.parse(pythonOutput);
                    if (result.error) {
                        res.status(500).json({ 
                            success: false, 
                            error: result.error 
                        });
                    } else {
                        res.json({ 
                            success: true, 
                            message: '热点趋势分析成功',
                            data: result
                        });
                    }
                } catch (parseError) {
                    console.error('解析Python输出失败:', parseError);
                    res.status(500).json({ 
                        success: false, 
                        error: '解析热点趋势数据失败', 
                        python_output: pythonOutput, 
                        python_error: pythonError
                    });
                }
            } else {
                console.error(`Python进程退出，代码: ${code}`);
                res.status(500).json({ 
                    success: false, 
                    error: '分析热点趋势失败', 
                    details: pythonError || '未知错误' 
                });
            }
        });

        pythonProcess.on('error', (err) => {
            console.error('启动Python进程失败:', err);
            res.status(500).json({ success: false, error: '启动Python进程失败', details: err.message });
        });

    } catch (err) {
        console.error('分析热点趋势时出错:', err);
        res.status(500).json({ success: false, error: err.message });
    }
});

// 分析API端点
app.post('/api/analyze', async (req, res) => {
    const { query, maxResults = 5, daysBack = 30 } = req.body;
    
    if (!query) {
        return res.status(400).json({ 
            success: false, 
            error: '缺少搜索查询参数' 
        });
    }
    
    console.log(`开始分析: ${query}`);
    
    try {
        // 调用Python分析脚本
        const pythonProcess = spawn('python3', ['analyze_papers.py', query], {
            cwd: __dirname,
            env: { 
                ...process.env, 
                MAX_RESULTS: maxResults, 
                DAYS_BACK: daysBack 
            }
        });
        
        let output = '';
        let errorOutput = '';
        
        pythonProcess.stdout.on('data', (data) => {
            output += data.toString();
            console.log('Python输出:', data.toString());
        });
        
        pythonProcess.stderr.on('data', (data) => {
            errorOutput += data.toString();
            console.error('Python错误:', data.toString());
        });
        
        pythonProcess.on('close', (code) => {
            if (code === 0) {
                console.log('分析完成');
                res.json({
                    success: true,
                    message: '分析完成',
                    results: [
                        { type: 'learning_path', status: 'completed' },
                        { type: 'ai_summary', status: 'completed' },
                        { type: 'paper_recommendations', status: 'completed' },
                        { type: 'research_directions', status: 'completed' },
                        { type: 'hot_trends_analysis', status: 'completed' }
                    ]
                });
            } else {
                console.error('Python脚本执行失败，退出码:', code);
                res.status(500).json({
                    success: false,
                    error: '分析失败: ' + errorOutput
                });
            }
        });
        
    } catch (error) {
        console.error('调用Python脚本时出错:', error);
        res.status(500).json({ 
            success: false, 
            error: error.message 
        });
    }
});

// 获取结果文件列表
app.get('/api/results', (req, res) => {
    try {
        const outputDir = path.join(__dirname, 'output');
        const results = {};
        
        // 扫描各个输出目录
        const dirs = ['learning_paths', 'summaries', 'recommendations', 'research_directions', 'trend_analysis'];
        
        dirs.forEach(dir => {
            const dirPath = path.join(outputDir, dir);
            if (fs.existsSync(dirPath)) {
                const files = fs.readdirSync(dirPath)
                    .filter(file => file.endsWith('.json'))
            .sort()
                    .reverse(); // 最新的在前
                
                if (files.length > 0) {
                    results[dir] = files[0]; // 返回最新文件
                }
            }
        });
        
        // 如果没有找到分目录的文件，尝试从主分析结果文件获取
        if (Object.keys(results).length === 0) {
            const analysisFiles = fs.readdirSync(outputDir)
                .filter(file => file.startsWith('analysis_results_') && file.endsWith('.json'))
            .sort()
            .reverse();
        
            if (analysisFiles.length > 0) {
                const latestFile = analysisFiles[0];
                const filePath = path.join(outputDir, latestFile);
                const content = JSON.parse(fs.readFileSync(filePath, 'utf8'));
                
                // 返回主分析结果
            res.json({
                success: true,
                    results: content.results,
                    search_query: content.search_query,
                    timestamp: content.analysis_timestamp
                });
                return;
            }
        }
        
        res.json({ success: true, results });
    } catch (error) {
        res.status(500).json({ 
            success: false, 
            error: error.message 
        });
    }
});

// 获取具体结果文件内容
app.get('/api/results/:type/:filename', (req, res) => {
    try {
    const { type, filename } = req.params;
        const filePath = path.join(__dirname, 'output', type, filename);
        
        if (!fs.existsSync(filePath)) {
            return res.status(404).json({ 
                success: false, 
                error: '文件不存在' 
            });
        }
        
        const content = fs.readFileSync(filePath, 'utf8');
        const data = JSON.parse(content);
        
        res.json({ success: true, data });
    } catch (error) {
        res.status(500).json({ 
            success: false, 
            error: error.message 
        });
    }
});

// LangGraph工作流API端点
app.post('/api/workflow', async (req, res) => {
    const { query, maxResults = 10, sortBy = 'relevance', sortOrder = 'descending' } = req.body;
    
    if (!query) {
        return res.status(400).json({ 
            success: false, 
            error: '缺少搜索查询参数' 
        });
    }
    
    console.log(`启动LangGraph工作流: ${query}, 数量: ${maxResults}`);
    
    try {
        // 调用Python工作流脚本
        const pythonProcess = spawn('python3', ['simple_workflow.py', query, maxResults, sortBy, sortOrder], {
            cwd: __dirname,
            env: { 
                ...process.env
            }
        });

        let pythonOutput = '';
        let pythonError = '';

        pythonProcess.stdout.on('data', (data) => {
            pythonOutput += data.toString();
            console.log(`工作流输出: ${data.toString().trim()}`);
        });

        pythonProcess.stderr.on('data', (data) => {
            pythonError += data.toString();
            console.error(`工作流错误: ${data.toString().trim()}`);
        });

        pythonProcess.on('close', (code) => {
            if (code === 0) {
                try {
                    // 解析工作流结果
                    const result = JSON.parse(pythonOutput);
                    res.json({ 
                        success: true, 
                        message: 'LangGraph工作流执行完成',
                        data: result
                    });
                } catch (parseError) {
                    console.error('解析工作流输出失败:', parseError);
                    res.status(500).json({ 
                        success: false, 
                        error: '解析工作流结果失败', 
                        python_output: pythonOutput, 
                        python_error: pythonError
                    });
                }
    } else {
                console.error(`工作流进程退出，代码: ${code}`);
                res.status(500).json({ 
                    success: false, 
                    error: 'LangGraph工作流执行失败', 
                    details: pythonError || '未知错误' 
                });
            }
        });

        pythonProcess.on('error', (err) => {
            console.error('启动工作流进程失败:', err);
            res.status(500).json({ success: false, error: '启动工作流进程失败', details: err.message });
        });

    } catch (err) {
        console.error('执行工作流时出错:', err);
        res.status(500).json({ success: false, error: err.message });
    }
});

// 健康检查
app.get('/api/health', (req, res) => {
    res.json({ 
        success: true, 
        message: '服务器运行正常',
        timestamp: new Date().toISOString()
    });
});

// 启动服务器
app.listen(PORT, () => {
    console.log(`🚀 服务器运行在端口 ${PORT}`);
    console.log(`📱 前端地址: http://localhost:${PORT}`);
    console.log(`🔧 API地址: http://localhost:${PORT}/api`);
});