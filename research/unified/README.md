# PJSK 统一研究页

在同一个页面切换角色关系雷达、周年趋势和歌曲统计。三个视图从仓库中的研究 HTML 生成，进入对应标签时再加载。旧的 `radar/`、`timeline/`、`music/` 地址会转到统一页的对应标签。雷达链接可以带上角色、歌手、显示模式和量尺。

## 从仓库构建

```sh
python3 research/unified/build.py --out /tmp/pjsk-pages --source-ref "$(git rev-parse HEAD)"
node research/unified/verify-unified.mjs /tmp/pjsk-pages research
```

构建只需 Python 3。校验使用 Node.js，核对数据、视图交互和旧网址跳转。构建结果可部署到仓库的 GitHub Pages。 [线上统一研究页](https://hachimiku39.github.io/PJSK-Virtual-Singer-OC-Relationship-Research/)
