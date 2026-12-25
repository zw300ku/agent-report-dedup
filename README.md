# 定时 Agent 只报变化 (agent-report-dedup)

定时任务最烦的不是失败，是同一句失败一天报八遍。人看麻了，真变化反而被淹掉。

这个小技能给每轮报告先过一遍去重检查：

- 第一次出现：报。
- 状态、原因或关键事实变了：报。失败变成功标 recovered，并带上之前连着失败了几轮。
- 一模一样：不报，只把 streak 计数加一，状态文件里留痕。
- 连着重复到阈值（默认再攒 8 轮）：报一次 still_failing。只报变化不等于把故障藏起来，长期没解决的必须定期露面。

## 用法

```bash
python3 scripts/report_dedup.py --state state.json --job x-post \
  --status no_op --reason phone_browser_unavailable \
  --facts '{"queue_remaining": 5}'
# {"notify": false, "why": "repeat_suppressed", "streak": 2}
```

notify 为 true 才发消息；false 就只记日志。状态文件是本地 JSON，不联网。

## 实话

- 这是通知层去重，不修故障本身。任务该重试还得重试。
- 关键事实选错会误判：把每轮都变的数字（如当前时间、随机 ID）放进 facts，永远判成变化；把真正要紧的数字漏掉，变化会被吞。只放「变了就值得打扰人」的事实。
- 思路借了 Prometheus Alertmanager 的去重与 repeat_interval（同一告警不重复发、隔一段时间再提醒），缩到一个脚本给 Agent 定时任务用。参考：https://github.com/prometheus/alertmanager

## 测试

```bash
python3 -m unittest discover -s tests -v
```

8 个测试，全过。

MIT 协议。
