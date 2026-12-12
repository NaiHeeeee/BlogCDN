# BlogCDN

[NaiHeのいえ](https://naihee.com) 的静态资源仓库，配合 [Blog](https://github.com/NaiHeeeee/Blog) 使用。

## 资源路径

| 目录 | 用途 |
| --- | --- |
| `img/` | 原始壁纸、文章封面和插图 |
| `img/thumb/` | 320 像素宽的壁纸预览 |
| `img/mobile/` | 最大宽度 1080 像素的移动端壁纸 |
| `fonts/lxgw-screen/` | 默认字体、首页字集和分片样式 |
| `fonts/split/` | 六款可选中文字体的 WOFF2 分片 |
| `fonts/` | 完整字体、图标字体和授权文件 |
| `badge/` | 页脚徽章 |

原图与两种预览版本使用相同文件名。更新字体分片时请使用新的内容哈希文件名，同步更新博客内的字体样式，并保留原文件供历史页面访问。

## 发布流程

- `NaiHe/bitiful-assets` 分支触发缤纷云同步。脚本仅处理指定的公开资源，先上传分片和预览图，再处理其他资源及样式、首页。使用 ETag、内容类型和缓存头验证对象，不删除桶内旧文件。
- `main` 分支触发 npm 自动补丁版本发布。合并前先确认专用分支的同步任务成功，发布后用 `npm view naihe-blogcdn version` 检查版本。
- 网站通常从 `https://cdn.naihee.cn/` 加载资源。中国大陆分流由博客的 Service Worker 负责。缤纷云有来源限制，请使用获准的博客域名测试。

## 缓存与验证

缤纷云为带哈希的字体设置一年缓存，普通图片为 30 天，CSS 和 JS 为一小时，首页每次重新验证。其他分发节点可能覆盖源站缓存头。

以壁纸缩略图为例，上传后可检查图片类型和缓存头。

```sh
curl -I -e https://blog.naihee.cn/ https://naihe-blogcdn.s3.bitiful.net/img/thumb/dm15.webp
```

字体及图片的版权归各自权利人所有。转用前请核对对应授权文件。
