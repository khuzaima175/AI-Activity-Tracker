"""Shared title privacy policy. Never return excluded content to consumers."""

import re
import copy
from core.config import PrivacyConfig


def sanitize_title(process: str, title: str, policy: PrivacyConfig):
    """Return None for exclusion, otherwise alias then protected-mask the title.

    Protected rules evaluate both the source and alias. Whole-word matching avoids
    masking Embankment for Bank; domain and alias rules remain literal substrings.
    """
    if process.casefold() in {p.casefold() for p in policy.ignored_apps}:
        return None
    if any(p.casefold() in title.casefold() for p in policy.ignored_titles):
        return None
    result = title or "Untitled Window"
    for pattern, alias in policy.custom_title_masks.items():
        if pattern.casefold() in title.casefold():
            result = alias
            break
    for term in policy.mask_titles:
        if not term:
            continue
        pattern = r"(?<!\w)" + re.escape(term) + r"(?!\w)"
        if re.search(pattern, title, re.IGNORECASE) or re.search(pattern, result, re.IGNORECASE):
            return f"[Protected {term} Content]"
    return result


def sanitize_day(data, policy):
    """Reapply current privacy rules to historic/snapshot data before AI use."""
    result = copy.deepcopy(data)
    from core.sensory_engine import _scrub_file_paths
    activities, excluded = {}, 0
    for process, titles in data.get('activities',{}).items():
        for title, seconds in titles.items():
            clean = sanitize_title(process,title,policy)
            if clean is None or process == 'Excluded':
                excluded += seconds
                continue
            clean = _scrub_file_paths(clean)
            target=activities.setdefault(process,{})
            target[clean]=target.get(clean,0)+seconds
    blocks=[]
    for block in data.get('timeline_blocks',[]):
        clean=sanitize_title(block.get('process',''),block.get('title',''),policy)
        if clean is not None and block.get('process') != 'Excluded':
            blocks.append({**block,'title':_scrub_file_paths(clean)})
    result.update(activities=activities,timeline_blocks=blocks,
                  total_tracked_seconds=max(0,data.get('total_tracked_seconds',0)-excluded))
    return result
