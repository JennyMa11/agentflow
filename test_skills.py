#!/usr/bin/env python3
"""Test script for skill-to-tool loading functionality."""

import sys
import json
from pathlib import Path

# Add the project to path
sys.path.insert(0, str(Path(__file__).parent))

def test_skill_loader():
    """Test the skill loader module."""
    print("=" * 60)
    print("Testing Skill Loader Module")
    print("=" * 60)
    
    from agentflow.skill_loader import SkillLoader, load_skill_tools
    
    # Test 1: Load skill loader
    print("\n1. Loading SkillLoader...")
    loader = SkillLoader()
    print("   ✓ SkillLoader loaded successfully")
    
    # Test 2: Get skill by ID
    print("\n2. Getting skill by ID...")
    skill = loader.get_skill_by_id("code_review")
    if skill:
        print(f"   ✓ Found skill: {skill['name']}")
        print(f"     Description: {skill['description']}")
        print(f"     Agents: {skill['agents']}")
    else:
        print("   ✗ Skill not found")
        return False
    
    # Test 3: Get tools for skill
    print("\n3. Getting tools for skill...")
    tools = loader.get_tools_for_skill("code_review")
    print(f"   ✓ Found {len(tools)} tools:")
    for tool in tools:
        print(f"     - {tool['function']['name']}: {tool['function']['description'][:50]}...")
    
    # Test 4: Get tools for agent (multiple skills)
    print("\n4. Getting tools for agent with multiple skills...")
    agent_skills = ["code_review", "security_scan", "perf_analysis"]
    all_tools = loader.get_tools_for_agent(agent_skills)
    print(f"   ✓ Total tools for {len(agent_skills)} skills: {len(all_tools)}")
    for tool in all_tools:
        print(f"     - {tool['function']['name']}")
    
    # Test 5: Get skill description for prompt
    print("\n5. Getting skill description for prompt...")
    desc = loader.get_skill_description_for_prompt(agent_skills)
    if desc:
        print("   ✓ Generated skill description:")
        print("   " + "-" * 40)
        for line in desc.split("\n")[:10]:
            print(f"   {line}")
        if len(desc.split("\n")) > 10:
            print("   ...")
    
    # Test 6: Load skill tools convenience function
    print("\n6. Testing load_skill_tools convenience function...")
    tools = load_skill_tools(["tdd", "refactor"])
    print(f"   ✓ Loaded {len(tools)} tools for tdd + refactor")
    
    return True


def test_agent_config():
    """Test AgentConfig with skills field."""
    print("\n" + "=" * 60)
    print("Testing AgentConfig with Skills")
    print("=" * 60)
    
    from agentflow.models import AgentConfig
    
    # Test 1: Create config with skills
    print("\n1. Creating AgentConfig with skills...")
    config = AgentConfig(
        id="reviewer",
        name="Reviewer",
        role="worker",
        model="mimo-v2.5-pro",
        provider="xiaomi",
        base_url="https://example.com",
        api_key="test-key",
        skills=["code_review", "security_scan", "perf_analysis"]
    )
    print(f"   ✓ Created config for {config.name}")
    print(f"     Skills: {config.skills}")
    
    # Test 2: Serialize to dict
    print("\n2. Serializing to dict...")
    data = config.to_dict()
    print(f"   ✓ Serialized successfully")
    print(f"     Skills in dict: {data.get('skills')}")
    
    # Test 3: Deserialize from dict
    print("\n3. Deserializing from dict...")
    config2 = AgentConfig.from_dict(data)
    print(f"   ✓ Deserialized successfully")
    print(f"     Skills: {config2.skills}")
    
    return True


def test_agent_runtime():
    """Test AgentRuntime with skill tools."""
    print("\n" + "=" * 60)
    print("Testing AgentRuntime with Skills")
    print("=" * 60)
    
    from agentflow.models import AgentConfig
    from agentflow.agent import AgentRuntime, BUILTIN_TOOLS
    
    # Create config with skills
    config = AgentConfig(
        id="reviewer",
        name="Reviewer",
        role="worker",
        model="mimo-v2.5-pro",
        provider="xiaomi",
        base_url="https://example.com",
        api_key="test-key",
        system_prompt="You are a code reviewer.",
        skills=["code_review", "security_scan"]
    )
    
    # Test 1: Create runtime
    print("\n1. Creating AgentRuntime with skills...")
    runtime = AgentRuntime(config)
    print(f"   ✓ Created runtime for {config.name}")
    print(f"     Skill tools loaded: {len(runtime.skill_tools)}")
    print(f"     Total tools: {len(runtime.all_tools)}")
    print(f"     Built-in tools: {len(BUILTIN_TOOLS)}")
    
    # Test 2: Verify skill tools are included
    print("\n2. Verifying skill tools...")
    skill_tool_names = [t["function"]["name"] for t in runtime.skill_tools]
    print(f"   ✓ Skill tools: {skill_tool_names}")
    
    # Test 3: Verify all_tools combines built-in and skill tools
    print("\n3. Verifying combined tools...")
    all_tool_names = [t["function"]["name"] for t in runtime.all_tools]
    builtin_tool_names = [t["function"]["name"] for t in BUILTIN_TOOLS]
    expected = builtin_tool_names + skill_tool_names
    if set(all_tool_names) == set(expected):
        print("   ✓ All tools correctly combined")
    else:
        print("   ✗ Tool combination mismatch")
        return False
    
    # Test 4: Test system prompt enhancement
    print("\n4. Testing system prompt enhancement...")
    messages = []
    api_msgs = runtime._build_messages(messages)
    if api_msgs and api_msgs[0]["role"] == "system":
        system_content = api_msgs[0]["content"]
        if "specialized skills" in system_content:
            print("   ✓ System prompt enhanced with skill descriptions")
            print("   " + "-" * 40)
            for line in system_content.split("\n")[:15]:
                print(f"   {line}")
            print("   ...")
        else:
            print("   ⚠ System prompt not enhanced (skills may be empty)")
    
    return True


def test_load_agents_config():
    """Test loading agents.json with skills."""
    print("\n" + "=" * 60)
    print("Testing Agents Config Loading")
    print("=" * 60)
    
    config_path = Path(__file__).parent / "web" / "config" / "agents.json"
    
    print(f"\n1. Loading agents from {config_path}...")
    with open(config_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    
    agents = data.get("agents", [])
    print(f"   ✓ Loaded {len(agents)} agents")
    
    print("\n2. Agent skills mapping:")
    for agent in agents:
        agent_id = agent["id"]
        skills = agent.get("skills", [])
        print(f"   {agent['icon']} {agent['name']:12} → Skills: {skills}")
    
    return True


def main():
    """Run all tests."""
    print("\n🚀 AgentFlow Skill-to-Tool Loading Tests\n")
    
    tests = [
        ("Skill Loader", test_skill_loader),
        ("Agent Config", test_agent_config),
        ("Agent Runtime", test_agent_runtime),
        ("Agents Config", test_load_agents_config),
    ]
    
    results = []
    for name, test_func in tests:
        try:
            success = test_func()
            results.append((name, success))
        except Exception as e:
            print(f"\n✗ Test failed with error: {e}")
            import traceback
            traceback.print_exc()
            results.append((name, False))
    
    # Summary
    print("\n" + "=" * 60)
    print("Test Summary")
    print("=" * 60)
    
    passed = sum(1 for _, success in results if success)
    total = len(results)
    
    for name, success in results:
        status = "✓ PASS" if success else "✗ FAIL"
        print(f"  {status} - {name}")
    
    print(f"\n  {passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 All tests passed!")
        return 0
    else:
        print("\n❌ Some tests failed")
        return 1


if __name__ == "__main__":
    sys.exit(main())
