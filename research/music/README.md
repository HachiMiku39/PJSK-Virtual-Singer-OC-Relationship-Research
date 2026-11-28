# 五团歌曲与虚拟歌手占比

打开[交互统计](index.html)。可切换团队和歌曲范围，比较六位VS的曲数及占比，点击歌手查阅曲目和歌唱署名。下载HTML后可离线打开，曲目外链需要联网。

统计使用截至2026年11月28日的日服常规 SEKAI 版。全部口径下，五团共有411条团队与曲目组合，其中386条有至少一位指定VS参与。

| 团队 | 总曲数 | 带VS曲数 | 初音未来 | 镜音铃 | 镜音连 | 巡音流歌 | MEIKO | KAITO |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Leo/need | 82 | 78 | 34 | 11 | 9 | 10 | 8 | 6 |
| MORE MORE JUMP！ | 82 | 79 | 32 | 14 | 9 | 9 | 9 | 8 |
| Vivid BAD SQUAD | 82 | 77 | 22 | 10 | 13 | 12 | 11 | 14 |
| Wonderlands×Showtime | 82 | 76 | 18 | 14 | 18 | 10 | 10 | 12 |
| 25时，在Nightcord。 | 83 | 76 | 32 | 8 | 11 | 9 | 11 | 6 |

- **带VS曲目覆盖率**用歌手参与的曲数除以该团带VS的独立曲数。WxS里未来和连各18首，覆盖率分别是18÷76＝23.7%。多人合作时，所有歌手覆盖率可合计超过100%。
- **参与次数占比**用歌手参与的曲数除以该团六位VS参与曲数之和。WxS共有82次VS参与，未来与连各占18÷82＝22.0%。
- 团队从每个常规 SEKAI 声乐版本中具名OC的归属判断。仅有一个团队时纳入。同曲ID、同团队、同歌手只计一次。跨团版本排除，另有本团正式声乐版时，该版本独立判断。
- 仅从常规 `sekai` 声乐版读取六人的具名署名。VS原唱、Another Vocal、愚人节、Connect Live专用版本和截止日已结束的限时曲不计。没有指定VS的本团曲目计入该团总曲数，可在明细单独筛选。
- 书下曲范围使用游戏的 `isNewlyWrittenMusic` 标记，涵盖符合条件的游戏委托曲。游戏目录与各实体专辑发行的曲目范围不同。参与曲数可用于比较歌曲曝光，剧情关系强度见[评分与证据](../all-characters/refined-ranking.md)。

计算依赖 `musics.json`、`musicVocals.json`、`gameCharacters.json` 和 `limitedTimeMusics.json`。数据来源为 [Team Haruki 日服主数据 v7.1.0.92 快照](https://github.com/Team-Haruki/haruki-sekai-master/tree/f25a76621092617bd2dbc157204d61eb28b8c704/master)。曲名和声乐版本也可在 [Moesekai](https://pjsk.moe/ja-jp/music/) 查询。版本号参见 [Moesekai 主数据更新记录](https://pjsk.moe/ja-jp/masterdata-diff/)。

将四个源文件放进同一个目录可重建 [统计数据](music-data.json) 及HTML。

```sh
python3 research/music/build_music.py --master-dir /path/to/master \
  --through 2026-11-28 --source-commit f25a76621092617bd2dbc157204d61eb28b8c704
```
