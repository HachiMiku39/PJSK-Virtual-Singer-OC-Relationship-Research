# 日服全文复评的日期补核

全文批次固定为日文转录 d455062747ce，合计 4,265 份文件、4,480 段、617,065 行。日期补核通过独立的 [date-overrides.json](date-overrides.json) 生效。该文件登记所依据批次清单的 SHA256，每个补核窗口记录原文段 ID、原始行号、日服日期、日服主数据记录 ID 和依据。批次编号、文本和校验值沿用原清单。

|来源|补核窗口|日期口径|
|---|---:|---|
|虚拟演出|499|按演出 ID 和标题核对。473 条采用开放期间首场完场日，26 条无分场的周年虚拟留言采用上线日。|
|特别剧情|70|按特别剧情 ID、活动或篇章标题核对。恶之大罪联动开场采用首期档期结束日。|
|卡面|3|两张生日卡与一张周年卡采用实装日。|
|区域对话|1,090|按场景 ID 核对活动、档案或常设资源的开放条件。跨原始批次的场景分成窗口，场景合计 1,077。|
|自我介绍|52|26 位角色的进级前档案采用一周年截点。进级后档案采用三周年刷新日。|
|MySEKAI|2,246|已确认可制作的家具反应采用周年截点。六周年首批新门对话及 2026 年 10、11 月两批新增家具采用官方实装日。玩家实录命中的 27 段采用页面最后修改日。|

公开场次、活动、卡面和区域对话使用 2026 年 11 月 27 日的日服主数据。三张卡的实装日与对应首次卡池开始日相同。区域对话同时查动作组、解锁条件及事件章号。 [虚拟演出](https://github.com/Team-Haruki/haruki-sekai-master/blob/f25a76621092617bd2dbc157204d61eb28b8c704/master/virtualLives.json) · [特别剧情](https://github.com/Team-Haruki/haruki-sekai-master/blob/f25a76621092617bd2dbc157204d61eb28b8c704/master/specialStories.json) · [卡面实装](https://github.com/Team-Haruki/haruki-sekai-master/blob/f25a76621092617bd2dbc157204d61eb28b8c704/master/cards.json) · [卡池开放](https://github.com/Team-Haruki/haruki-sekai-master/blob/f25a76621092617bd2dbc157204d61eb28b8c704/master/gachas.json) · [区域场景](https://github.com/Team-Haruki/haruki-sekai-master/blob/f25a76621092617bd2dbc157204d61eb28b8c704/master/actionSets.json) · [解锁条件](https://github.com/Team-Haruki/haruki-sekai-master/blob/f25a76621092617bd2dbc157204d61eb28b8c704/master/releaseConditions.json) · [事件章号](https://github.com/Team-Haruki/haruki-sekai-master/blob/f25a76621092617bd2dbc157204d61eb28b8c704/master/eventStories.json)

## 进级前区域与角色档案

803 条进级前常设区域对话均与 2021 年 9 月 21 日日服主数据的 ID 和场景资源一致，按一周年可读上界计。SEGA 三周年更新明确新增可切回进级前区域对话的「記憶のカケラ」。同一更新刷新角色档案，26 个 `self_*` 剧情对应一周年前角色档案，26 个 `self_*_2nd` 剧情对应三周年档案。同一角色的两版原文按各自的版本标记分别划定。 [一周年前区域主数据](https://github.com/Sekai-World/sekai-master-db-diff/blob/e44998b21279dd598b2120b57cc5635d5a85ae17/actionSets.json) · [一周年前角色档案](https://github.com/Sekai-World/sekai-master-db-diff/blob/e44998b21279dd598b2120b57cc5635d5a85ae17/characterProfiles.json) · [三周年角色档案](https://github.com/Sekai-World/sekai-master-db-diff/blob/edbf6cf58310ebb77bd833b707bb7d02665da039/characterProfiles.json) · [SEGA 三周年更新](https://www.sega.jp/topics/detail/230929_1/) · [进级后档案实机记录](https://www.youtube.com/watch?v=8DzWscQI9j8)

恶之大罪世界的 16 条区域对话和开场采用首期档期结束日 2021 年 12 月 27 日。开场 `collaboration_akuno_op_01` 在转录中保留了内部测试名，实际资源与公开的「悪ノ大罪シリーズ導入ムービー」和后来复刻的开场一致。联动内容的公开时间用于标注，来源仍按其具体联动语境解释。 [SEGA 联动公告](https://www.sega.jp/topics/detail/211214_2/) · [2021 实机区域对话](https://www.youtube.com/watch?v=GghM10vSsnk) · [区域资源](https://pjsk.moe/ja-jp/story/area/limited_14/) · [首期公开开场](https://pjsk.moe/ja-jp/story/special/9/) · [复刻开场](https://pjsk.moe/ja-jp/story/special/61/)

## MySEKAI 对话

MySEKAI 日服于 2025 年 1 月 10 日实装。当前转录有 8,305 个带资源头的场景，含同一剧情在多名角色文件中的重复收录。六周年当天的公开转录中可找到 8,070 个同名、同文资源，比较时忽略每个文件里的场景序号和最后一行分隔空行。对话主数据的开放期只有一条共用占位记录，家具表也缺少实装日。资料登记和转录公开可以确定检索时间，日服内可读日期仍应查触发条件和发布证据。 [SEGA 与 Colorful Palette 实装公告](https://www.famitsu.com/article/202501/30059) · [六周年转录版本](https://github.com/ci-ke/ProjectSekai-story/commit/609bb247ec31334a07f88a1a83459393d05e6ad2) · [当前对话](https://github.com/Team-Haruki/haruki-sekai-master/blob/f25a76621092617bd2dbc157204d61eb28b8c704/master/mysekaiCharacterTalks.json) · [对话开放期表](https://github.com/Team-Haruki/haruki-sekai-master/blob/f25a76621092617bd2dbc157204d61eb28b8c704/master/mysekaiCharacterTalkTerms.json)

- 家具反应按同期实机、家具制作记录及反应专页交叉核对。匹配对话 ID、Lua、资源包、角色组、条件组、开放期、档案组和原文家具名，得到五周年 1,443 处、六周年 353 处可读上界。每个窗口的报告链接可在日期表中查到。 [自然款沙发实机](https://www.youtube.com/watch?v=RUltrQperTc) · [法式款沙发反应](https://appmedia.jp/pjsekai/78568613) · [同期度假家具](https://ameblo.jp/kokokororosekai2020/entry-12898585139.html) · [复古款沙发反应](https://appmedia.jp/pjsekai/79794134) · [旅馆家具制作记录](https://ameblo.jp/kokokororosekai2020/entry-12888716656.html) · [五周年对话](https://github.com/Sekai-World/sekai-master-db-diff/blob/08fe777e1155f18e3f858ad1fd4aa59341a5c732/mysekaiCharacterTalks.json) · [六周年对话](https://github.com/Sekai-World/sekai-master-db-diff/blob/52a48f82da2532aa5e3579ac0f6af73c4452a329/mysekaiCharacterTalks.json)
- 2026 年 9 月 30 日更新的交汇世界之门首批有 117 个匹配的 Lua 对话。每个对话在两名角色的原文中各收录一次，共 234 个窗口。后续 9 个对话的可读日仍待核。 [六周年官方网站](https://pjsekai.sega.jp/6th/game/index.html) · [7.0.0 更新摘要](https://spica.wiki/proseka/6th/update)
- 官方在 2026 年 10 月 21 日公告新增音乐厅与万圣节家具，11 月 19 日公告新增「みんなの教室」。精确匹配对应家具单一触发条件及同期新增 Lua，分别补核 120 和 69 个窗口。 [10 月 21 日官方账号档案](https://teapawt.org/pj_sekai?cursor=DAAHCgABHVS33Rw__-oLAAIAAAATMjExMjg0NjM1NTI0NDcxMTk3NAgAAwAAAAIAAA) · [11 月 19 日官方账号档案](https://www.xitter.cf/pj_sekai/status/2123245152945033698)

按原文标注的角色名单，MySEKAI 有 552 处 OC 和 VS 同台的场景，去除不同角色文件和不同家具中的同文记录后是 111 段。全部 111 段至少有一处能定位日服可读上界，其中 83 段截至五周年、28 段截至六周年。仍有 86 个原文段包含未定位可读日的场景，未定日的 80 处 OC 与 VS 同台场景都已有同文的已定日来源。对白中提及其他角色的独白仍需逐场核验。Colorful Palette 的开发负责人确认来访角色与本篇剧情相连，MySEKAI 的对白呈现他们的日常。 [Colorful Palette 开发者访谈](https://news.denfaminicogamer.jp/interview/250116p)

[MySEKAI 同文表](mysekai-text-aliases.json) 记录 80 处未定日场景与其已定日原文的逐行映射，涉及 40 份 Lua 脚本。映射区间舍去有不同资源 ID 或家具名称的场景头及末尾空白，区间内每一行均与对应原文完全一致。这里的日期是脚本通过已定日来源的可读上界，替代家具仍保留未定日状态。

全文扫描后另对 27 段独白或提及其他角色的场景做了实录补核。按同一场景的台词顺序拼接比对，统一字符宽度、空格和标点后，整段与实录表的单条记录一致。MORE MORE JUMP！14 段采用页面最后修改日 2026-04-19，Leo/need 13 段采用 2026-05-04，均为可读上界。已匹配的日文行号、页面修改时间和校验值见日期表。 [MORE MORE JUMP！实录](https://fujimoto-green.hatenablog.com/entry/prsk/mysekai-mmj) · [Leo/need 实录](https://fujimoto-green.hatenablog.com/entry/prsk/mysekai-leon)

活动 227《Leo/need Memories》的 20 段仍采用保守结算日 2026 年 11 月 29 日，日本时间，超出当前评分截点。官方确认活动从 11 月 25 日开始，剧情在活动期间按积分解锁，20 段均为既有重点故事的回顾。相应情节可引用原始公开版本。 [SEGA 与 Colorful Palette 活动公告](https://prtimes.jp/main/html/rd/p/000007855.000005397.html)

《AWAKE Real Pulse》于 11 月 28、29 日公演。固定转录收录已公开的前日谈，正式公演完整台词未取得，因此评分范围仍以固定转录为准。 [SEGA 公演日期](https://www.sega.jp/topics/detail/260925_8/)
