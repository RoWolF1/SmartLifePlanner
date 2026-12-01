import json, hashlib
from datasets import Dataset, DatasetDict
from transformers import AutoTokenizer
from training.llm_v3_config import ROOT_DIR, RAW_DATA_DIR, PROCESSED_DATA_DIR, REPORT_DIR

def main():
    tokenizer=AutoTokenizer.from_pretrained(str(ROOT_DIR/'models/generative/base'),local_files_only=True,trust_remote_code=False)
    report=json.loads((REPORT_DIR/'dataset_info.json').read_text(encoding='utf-8')); datasets={}; stats={}; seen=set(); families=set(); ids=set()
    for split,n in [('train',3500),('validation',750),('test',750)]:
        p=RAW_DATA_DIR/f'{split}.jsonl'; assert hashlib.sha256(p.read_bytes()).hexdigest()==report['sha256'][split]; rows=[json.loads(x) for x in p.read_text(encoding='utf-8').splitlines()]; assert len(rows)==n; fs=set(); features=[]
        for row in rows:
            m=row['messages']; assert [x['role'] for x in m]==['system','user','assistant']; key=(m[0]['content'],m[1]['content']); assert key not in seen and row['id'] not in ids; seen.add(key); ids.add(row['id']); fs.add(row['template_family']); prefix=tokenizer.apply_chat_template(m[:2],tokenize=True,add_generation_prompt=True); full=tokenizer.apply_chat_template(m,tokenize=True,add_generation_prompt=False); assert full[:len(prefix)]==prefix and len(prefix)<len(full)<=1024; features.append(dict(input_ids=full,attention_mask=[1]*len(full),labels=[-100]*len(prefix)+full[len(prefix):]))
        assert not fs & families; families.update(fs); datasets[split]=Dataset.from_list(features); stats[split]=dict(samples=n,max_tokens=max(len(x['input_ids']) for x in features),supervised_tokens=sum(sum(y!=-100 for y in x['labels']) for x in features))
    dest=PROCESSED_DATA_DIR/'tokenized_dataset'; assert not dest.exists(),f'Existing dataset: {dest}'; DatasetDict(datasets).save_to_disk(str(dest)); (REPORT_DIR/'tokenization_report.json').write_text(json.dumps(stats,indent=2),encoding='utf-8'); print(json.dumps(stats,indent=2)); print('PASS: tokenization and split checks')
if __name__=='__main__': main()
