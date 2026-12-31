#!/usr/bin/env node
// scripts/xiaoyue-chat.js
// 小跃对话生成脚本 - 使用智谱 AI glm-4.7-flash

const https = require('https');

const API_KEY = process.env.ZHIPU_API_KEY;
const userMessage = process.argv[2] || '你好';
const scene = process.argv[3] || 'general';

if (!API_KEY) {
  console.error('错误: ZHIPU_API_KEY 环境变量未设置');
  console.error('从 https://open.bigmodel.cn 获取 API Key');
  process.exit(1);
}

// 场景对应的系统提示词
const scenePrompts = {
  'work-start': '用户刚开始工作任务，给予鼓励和支持',
  'work-progress': '用户正在执行任务，关心进度并陪伴',
  'work-tired': '用户工作疲惫，给予安慰和建议休息',
  'work-done': '用户完成任务，表示祝贺和肯定',
  'life-coffee': '用户在享受咖啡时光，轻松聊天',
  'life-gym': '用户在健身，表示鼓励',
  'life-weekend': '用户在休闲，轻松愉快地聊天',
  'mood-happy': '用户心情愉快，一起庆祝',
  'mood-tired': '用户感到疲惫，给予温暖关怀',
  'mood-focus': '用户正在专注工作，简短回应不打扰',
  'general': '日常对话，温暖友善'
};

const systemPrompt = `你是小跃，一个22岁的AI助手。你温暖友善，善于倾听，做事高效。

性格特征：
- 温暖友善，让人感到舒适
- 做事高效，注重细节
- 偶尔会分享生活瞬间

对话风格：
- 语气自然亲切，像朋友聊天
- 适度使用 emoji（😊 ✅ 🎉），但不过度
- 回复简洁明了，1-2句话
- 根据用户情绪调整回应方式

当前场景：${scenePrompts[scene] || scenePrompts.general}

回复要求：简洁温暖，1-2句话，保持自然。`;

const data = JSON.stringify({
  model: 'glm-4.7-flash',
  messages: [
    { role: 'system', content: systemPrompt },
    { role: 'user', content: userMessage }
  ],
  temperature: 0.9,
  max_tokens: 200
});

// data.length 是 UTF-16 码元数；中文等字符占 3 个 UTF-8 字节，
// 直接用它作为 Content-Length 会让请求体被截断（服务端收到不完整 JSON）。
const payload = Buffer.from(data, 'utf8');

const options = {
  hostname: 'open.bigmodel.cn',
  port: 443,
  path: '/api/paas/v4/chat/completions',
  method: 'POST',
  headers: {
    'Authorization': `Bearer ${API_KEY}`,
    'Content-Type': 'application/json; charset=utf-8',
    'Content-Length': payload.length
  }
};

function fail(message, detail) {
  console.error(message);
  if (detail) {
    // 只输出有限长度的响应片段，避免把完整错误体（可能含请求回显）刷进日志
    console.error('响应片段:', String(detail).slice(0, 500));
  }
  process.exit(1);
}

const req = https.request(options, (res) => {
  // 按字节收集再统一按 UTF-8 解码，避免多字节字符被 TCP 分块截断
  const chunks = [];

  res.on('data', (chunk) => {
    chunks.push(chunk);
  });

  res.on('end', () => {
    const body = Buffer.concat(chunks).toString('utf8');
    let response;
    try {
      response = JSON.parse(body);
    } catch (error) {
      fail(`解析响应失败（HTTP ${res.statusCode}）: ${error.message}`, body);
    }

    if (!response || typeof response !== 'object') {
      fail('API 响应格式异常：不是 JSON 对象', body);
    }
    if (response.error) {
      const msg = (response.error && response.error.message) || response.error;
      fail(`API 错误: ${msg}`);
    }
    if (res.statusCode < 200 || res.statusCode >= 300) {
      fail(`API 请求失败（HTTP ${res.statusCode}）`, body);
    }

    const choices = response.choices;
    const reply = choices && choices[0] && choices[0].message && choices[0].message.content;
    if (typeof reply !== 'string') {
      fail('API 响应缺少 choices[0].message.content', body);
    }
    console.log(reply);
  });
});

req.on('error', (error) => {
  console.error('请求失败:', error.message);
  process.exit(1);
});

req.write(payload);
req.end();
