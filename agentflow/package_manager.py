"""Package Manager — Skill 包管理器

支持多种安装来源：
- 本地目录: ./my_skill/
- URL: https://example.com/skill.zip
- Git: github:user/repo
- npm: @agentflow/code_review

Usage:
    from agentflow.package_manager import PackageManager
    
    pm = PackageManager("./skills", "./packages/cache")
    
    # 从本地安装
    pm.install("./my_skill/", agent_id="coder")
    
    # 从 URL 安装
    pm.install("https://example.com/skill.zip")
    
    # 从 Git 安装
    pm.install("github:agentflow-skills/tdd")
    
    # 从 npm 安装
    pm.install("@agentflow/code_review")
"""

import json
import logging
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path
from typing import Optional

logger = logging.getLogger("agentflow.package_manager")


class InstallSource:
    """安装来源类型"""
    LOCAL = "local"
    URL = "url"
    GIT = "git"
    NPM = "npm"
    MARKETPLACE = "marketplace"


def detect_source(source: str) -> str:
    """自动检测安装来源类型"""
    # 本地路径
    if source.startswith("./") or source.startswith("../") or source.startswith("/"):
        return InstallSource.LOCAL

    # Git: github:user/repo 或 git+https://...
    if source.startswith("github:") or source.startswith("git+") or source.startswith("git@"):
        return InstallSource.GIT

    # npm: @scope/name 或 name
    if source.startswith("@") or (not "/" in source and not source.startswith("http")):
        # 排除本地目录名
        if not Path(source).exists():
            return InstallSource.NPM

    # URL
    if source.startswith("http://") or source.startswith("https://"):
        # 检查是否是 Git URL
        if "github.com" in source or "gitlab.com" in source:
            return InstallSource.GIT
        return InstallSource.URL

    # 默认本地
    return InstallSource.LOCAL


class PackageManager:
    """Skill 包管理器"""

    def __init__(self, skills_dir: str, cache_dir: str = ""):
        self.skills_dir = Path(skills_dir).resolve()
        self.cache_dir = Path(cache_dir).resolve() if cache_dir else self.skills_dir.parent / "packages" / "cache"

        # 确保目录存在
        self.skills_dir.mkdir(parents=True, exist_ok=True)
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def install(self, source: str, agent_id: Optional[str] = None,
                version: Optional[str] = None, force: bool = False) -> dict:
        """安装 Skill
        
        Args:
            source: 安装来源（本地路径/URL/Git/npm）
            agent_id: 可选，同时安装到指定 Agent
            version: 可选，指定版本
            force: 是否强制覆盖
            
        Returns:
            {"success": True, "skill_id": "...", "path": "..."}
        """
        source_type = detect_source(source)

        try:
            if source_type == InstallSource.LOCAL:
                return self._install_local(source, agent_id, force)
            elif source_type == InstallSource.URL:
                return self._install_url(source, agent_id, force)
            elif source_type == InstallSource.GIT:
                return self._install_git(source, agent_id, version, force)
            elif source_type == InstallSource.NPM:
                return self._install_npm(source, agent_id, version, force)
            else:
                return {"success": False, "error": f"Unknown source type: {source_type}"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _install_local(self, source: str, agent_id: Optional[str],
                       force: bool) -> dict:
        """从本地目录安装"""
        source_path = Path(source).resolve()

        if not source_path.exists():
            return {"success": False, "error": f"Path not found: {source}"}

        if not source_path.is_dir():
            return {"success": False, "error": f"Not a directory: {source}"}

        # 读取 skill.json
        skill_json = source_path / "skill.json"
        if not skill_json.exists():
            return {"success": False, "error": "Missing skill.json"}

        with open(skill_json, "r", encoding="utf-8") as f:
            config = json.load(f)

        skill_id = config.get("id")
        if not skill_id:
            return {"success": False, "error": "skill.json missing 'id' field"}

        # 检查是否已安装
        target_dir = self.skills_dir / skill_id
        if target_dir.exists() and not force:
            return {"success": False, "error": f"Skill '{skill_id}' already installed. Use --force to overwrite"}

        # 如果源路径和目标路径相同，跳过复制
        if source_path.resolve() != target_dir.resolve():
            # 复制到 skills 目录
            if target_dir.exists():
                shutil.rmtree(target_dir)
            shutil.copytree(source_path, target_dir)

        # 如果指定了 agent_id，创建符号链接
        if agent_id:
            self._link_to_agent(skill_id, agent_id)

        return {
            "success": True,
            "skill_id": skill_id,
            "source": InstallSource.LOCAL,
            "path": str(target_dir),
            "agent_id": agent_id
        }

    def _install_url(self, url: str, agent_id: Optional[str],
                     force: bool) -> dict:
        """从 URL 安装（下载 zip/tar.gz）"""
        # 下载到缓存
        cache_file = self.cache_dir / f"skill_{hash(url) % 10000}.zip"

        try:
            logger.info("Downloading from %s...", url)
            urllib.request.urlretrieve(url, str(cache_file))
        except Exception as e:
            return {"success": False, "error": f"Download failed: {e}"}

        # 解压到临时目录
        with tempfile.TemporaryDirectory() as tmp_dir:
            try:
                if zipfile.is_zipfile(cache_file):
                    with zipfile.ZipFile(cache_file, 'r') as zf:
                        zf.extractall(tmp_dir)
                else:
                    # 尝试 tar.gz
                    import tarfile
                    if tarfile.is_tarfile(cache_file):
                        with tarfile.open(cache_file, 'r:*') as tf:
                            tf.extractall(tmp_dir)
                    else:
                        return {"success": False, "error": "Unsupported archive format"}
            except Exception as e:
                return {"success": False, "error": f"Extract failed: {e}"}

            # 查找 skill.json
            skill_json_files = list(Path(tmp_dir).rglob("skill.json"))
            if not skill_json_files:
                return {"success": False, "error": "No skill.json found in archive"}

            # 使用包含 skill.json 的目录
            skill_dir = skill_json_files[0].parent
            return self._install_local(str(skill_dir), agent_id, force)

    def _install_git(self, source: str, agent_id: Optional[str],
                     version: Optional[str], force: bool) -> dict:
        """从 Git 仓库安装"""
        # 解析 Git URL
        if source.startswith("github:"):
            repo_path = source[7:]  # 去掉 "github:"
            git_url = f"https://github.com/{repo_path}.git"
        elif source.startswith("git+"):
            git_url = source[4:]
        else:
            git_url = source

        # 克隆到临时目录
        with tempfile.TemporaryDirectory() as tmp_dir:
            clone_dir = Path(tmp_dir) / "repo"

            cmd = ["git", "clone", "--depth=1"]
            if version:
                cmd.extend(["--branch", version])
            cmd.extend([git_url, str(clone_dir)])

            logger.info("Cloning %s...", git_url)
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)

            if result.returncode != 0:
                return {"success": False, "error": f"Git clone failed: {result.stderr}"}

            # 查找 skill.json（可能在根目录或子目录）
            skill_json_files = list(clone_dir.rglob("skill.json"))
            if not skill_json_files:
                return {"success": False, "error": "No skill.json found in repository"}

            skill_dir = skill_json_files[0].parent
            return self._install_local(str(skill_dir), agent_id, force)

    def _install_npm(self, package: str, agent_id: Optional[str],
                     version: Optional[str], force: bool) -> dict:
        """从 npm 安装"""
        # 构建包名
        pkg_spec = package
        if version:
            pkg_spec = f"{package}@{version}"

        with tempfile.TemporaryDirectory() as tmp_dir:
            # npm install
            cmd = ["npm", "install", pkg_spec, "--prefix", tmp_dir]

            logger.info("Installing %s from npm...", pkg_spec)
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)

            if result.returncode != 0:
                return {"success": False, "error": f"npm install failed: {result.stderr}"}

            # 查找 skill.json
            node_modules = Path(tmp_dir) / "node_modules"
            skill_json_files = list(node_modules.rglob("skill.json"))

            if not skill_json_files:
                return {"success": False, "error": "No skill.json found in npm package"}

            skill_dir = skill_json_files[0].parent
            return self._install_local(str(skill_dir), agent_id, force)

    def uninstall(self, skill_id: str) -> dict:
        """卸载 Skill"""
        skill_dir = self.skills_dir / skill_id

        if not skill_dir.exists():
            return {"success": False, "error": f"Skill '{skill_id}' not found"}

        # 删除目录
        shutil.rmtree(skill_dir)

        # 删除所有 Agent 中的符号链接
        self._unlink_from_all_agents(skill_id)

        return {"success": True, "skill_id": skill_id}

    def list_installed(self) -> list[dict]:
        """列出已安装的 Skill"""
        skills = []

        if not self.skills_dir.exists():
            return skills

        for item in sorted(self.skills_dir.iterdir()):
            if not item.is_dir():
                continue

            skill_json = item / "skill.json"
            if not skill_json.exists():
                continue

            try:
                with open(skill_json, "r", encoding="utf-8") as f:
                    config = json.load(f)
                config["path"] = str(item)
                config["installed"] = True
                skills.append(config)
            except (json.JSONDecodeError, IOError):
                continue

        return skills

    def _link_to_agent(self, skill_id: str, agent_id: str) -> bool:
        """将 Skill 链接到 Agent 目录"""
        # Agent skills 目录在 agents/{agent_id}/skills/
        agents_dir = self.skills_dir.parent / "agents"
        agent_skills_dir = agents_dir / agent_id / "skills"
        agent_skills_dir.mkdir(parents=True, exist_ok=True)

        source = self.skills_dir / skill_id
        target = agent_skills_dir / skill_id

        # 如果已存在，先删除
        if target.exists() or target.is_symlink():
            if target.is_symlink():
                target.unlink()
            else:
                shutil.rmtree(target)

        # 创建符号链接（或复制）
        try:
            target.symlink_to(source.resolve())
        except OSError:
            # Windows 或权限问题，使用复制
            shutil.copytree(source, target)

        return True

    def _unlink_from_all_agents(self, skill_id: str) -> None:
        """从所有 Agent 中移除 Skill 链接"""
        agents_dir = self.skills_dir.parent / "agents"
        if not agents_dir.exists():
            return

        for agent_dir in agents_dir.iterdir():
            if not agent_dir.is_dir():
                continue

            skill_link = agent_dir / "skills" / skill_id
            if skill_link.exists() or skill_link.is_symlink():
                if skill_link.is_symlink():
                    skill_link.unlink()
                elif skill_link.is_dir():
                    shutil.rmtree(skill_link)

    def get_skill_info(self, skill_id: str) -> Optional[dict]:
        """获取已安装 Skill 的详细信息"""
        skill_dir = self.skills_dir / skill_id
        skill_json = skill_dir / "skill.json"

        if not skill_json.exists():
            return None

        with open(skill_json, "r", encoding="utf-8") as f:
            config = json.load(f)

        config["path"] = str(skill_dir)
        config["installed"] = True

        # 列出文件
        config["files"] = [str(f.relative_to(skill_dir)) for f in skill_dir.rglob("*") if f.is_file()]

        return config
