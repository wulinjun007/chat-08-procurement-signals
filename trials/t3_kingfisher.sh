#!/usr/bin/env bash
# kingfisher-collect 试跑：只做离线步骤（克隆、装依赖、列出爬虫），不实际抓取第三方平台
set -e
cd "$(dirname "$0")"
[ -d kingfisher-collect ] || flock /tmp/sidebiz-github.lock git clone --depth 1 https://github.com/open-contracting/kingfisher-collect.git
cd kingfisher-collect
python3 -m venv .kvenv && . .kvenv/bin/activate
timeout 300 pip install -q -r requirements.txt
scrapy list > ../kingfisher_spiders.txt
wc -l ../kingfisher_spiders.txt
