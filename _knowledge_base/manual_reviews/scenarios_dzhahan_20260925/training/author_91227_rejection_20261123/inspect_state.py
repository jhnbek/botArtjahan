from common import *

for filename in ('TRAINING_STATE.json','NEXT_MODEL_TASKS.json'):
    state=read(T/filename)
    keys={k:v for k,v in state.items() if k.startswith('current_')}
    for k,v in keys.items():
        if isinstance(v,(dict,list)): keys[k]=str(v)[:1800]
    print(filename,json.dumps(keys,ensure_ascii=False,indent=2))
    print('tasks',json.dumps([dict(id=x.get('id'),status=x.get('status'),task=x.get('task',x.get('title','')))
        for x in state.get('tasks',[]) if x.get('status') not in ('completed','complete','done')],ensure_ascii=False,indent=2))
