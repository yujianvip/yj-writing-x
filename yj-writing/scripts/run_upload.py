"""上传交接执行器：默认仅检查；--execute 才联网或运行 SAU。"""
import argparse
import hashlib
import json
import subprocess
from datetime import datetime,timezone
from pathlib import Path


def save(path,data):path.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
def check(task, task_path=None):
    if task.get('task_schema')!='yj-upload-1':raise ValueError('未知任务格式')
    if task_path is not None:
        task_path=Path(task_path).resolve()
        report_path=task_path.parent.parent/'交接报告.json'
        report=json.loads(report_path.read_text(encoding='utf-8-sig'))
        matches=[p for p in report['platforms'] if p.get('platform_id')==task.get('platform_id')]
        if task_path.name!='上传任务.json' or task_path.parent.name!=task.get('platform_id') or len(matches)!=1 or matches[0].get('task_sha256')!=hashlib.sha256(task_path.read_bytes()).hexdigest():
            raise ValueError('上传任务与交接报告不一致，请重新审稿导出')
    if not task.get('ready'):raise ValueError('任务尚不可交接：'+'；'.join(task.get('issues',[])))
    for name,expected in task['files'].items():
        path=Path(name)
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest()!=expected:raise ValueError('文件已修改或缺失，请重新审稿导出：'+name)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('task',type=Path);p.add_argument('--execute',action='store_true');p.add_argument('--sau-exe',type=Path);p.add_argument('--mode',choices=['draft','now','schedule'],default='draft');p.add_argument('--date')
    a=p.parse_args();task=json.loads(a.task.read_text(encoding='utf-8-sig'));check(task,a.task)
    if task.get('route') == 'postiz':raise ValueError('Postiz API 提交已停用；请重新导出网页发布交接包')
    if not a.execute:
        print(json.dumps({'validated':True,'route':task['route'],'executed':False,'notice':'SAU 网页任务可能直接发布；修改文件后须重新导出。'},ensure_ascii=False));return
    state=a.task.with_name('执行记录.json')
    if state.exists():raise ValueError('已有执行记录；先核查工具/平台状态，不自动重试，以免重复发布')
    if task['route']=='sau':
        if a.mode!='draft' or a.date:raise ValueError('本 SAU 交接版本只支持按任务立即提交，不接受 Postiz 的模式或定时参数')
        if not a.sau_exe or not a.sau_exe.is_file():raise ValueError('请指定真实 .venv/Scripts/sau.exe')
    else:raise ValueError('没有受支持的目标')
    save(state,{'status':'started','at':datetime.now(timezone.utc).isoformat(),'route':task['route']})
    try:
        if task['route']=='sau':
            result=subprocess.run([str(a.sau_exe.resolve()),*task['argv']],shell=False,check=False)
            if result.returncode:raise RuntimeError(f'SAU 返回 {result.returncode}；可能已有外部写入，请先核查')
            outcome={'status':'submitted','note':'SAU 流程结束，仍需平台核对'}
        save(state,outcome);print(json.dumps(outcome,ensure_ascii=False,indent=2))
    except Exception as exc:
        # 不记录可能包含凭据或远程正文的异常详情。
        old=json.loads(state.read_text(encoding='utf-8'));save(state,{**old,'status':'uncertain','error_type':type(exc).__name__,'note':'先核对平台，禁止盲目重试'})
        raise


if __name__=='__main__':main()
