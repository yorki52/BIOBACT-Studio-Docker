"""Installation and offline execution checks; only synthetic test reads."""
import argparse
import random
import re
import subprocess
import tempfile
from pathlib import Path


def run(args, cwd=None, timeout=600):
    print('$', ' '.join(map(str, args)), flush=True)
    p = subprocess.run(list(map(str, args)), cwd=cwd, text=True,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       timeout=timeout)
    print(p.stdout, flush=True)
    p.check_returncode()
    return p.stdout


def check():
    for exe in ['fastp', 'fastqc', 'quast.py', 'multiqc', 'mlst', 'abricate', 'amrfinder']:
        run([exe, '--version'])
    assert re.search(r'(?im)^\s*SPAdes.*\b3\.15\.5\b', run(['spades.py','--version'])), 'Wrong SPAdes version'
    assert run(['mlst','--list']).strip(), 'Missing MLST schemes'
    dbs = {l.split()[0].lower() for l in run(['abricate','--list']).splitlines() if l.split()}
    assert {'card','resfinder','vfdb','plasmidfinder'} <= dbs, 'Missing ABRicate databases'
    assert re.search(r'(?<![\d.])4\.2\.7(?![\d.])', run(['amrfinder','--version'])), 'Wrong AMRFinderPlus version'
    db_output = run(['amrfinder','--database_version'])
    match = re.search(r'(?im)database version:\s*(\d{4}-\d{2}-\d{2}\.\d+)', db_output)
    assert match, 'Unable to identify AMRFinderPlus database version'
    # The first CI log showed this database as the newer release.
    date, rev = match.group(1).split('.')
    assert (date, int(rev)) >= ('2026-10-29', 1), f'AMRFinderPlus database too old: {match.group(1)}'
    import openpyxl, psutil
    print('Environment checks OK', flush=True)


def smoke():
    with tempfile.TemporaryDirectory(prefix='biobact-smoke-') as tmp:
        p = Path(tmp)
        rng = random.Random(2026)
        seq = ''.join(rng.choices('ACGT', k=100000))
        fasta = p/'synthetic.fa'
        fasta.write_text('>synthetic_random_sequence\n'+seq+'\n')
        r1, r2 = p/'test_R1.fastq', p/'test_R2.fastq'
        with r1.open('w') as a, r2.open('w') as b:
            for i in range(25000):
                start = rng.randrange(len(seq)-350)
                x = seq[start:start+150]
                y = seq[start+200:start+350].translate(str.maketrans('ACGT','TGCA'))[::-1]
                a.write(f'@read{i}/1\n{x}\n+\n'+('I'*150)+'\n')
                b.write(f'@read{i}/2\n{y}\n+\n'+('I'*150)+'\n')
        for stage in ['raw_qc','clean_qc']:
            (p/stage).mkdir()
        run(['fastqc','--threads','1','--noextract','--outdir',p/'raw_qc',r1,r2])
        c1,c2=p/'clean_R1.fastq.gz',p/'clean_R2.fastq.gz'
        run(['fastp','--in1',r1,'--in2',r2,'--out1',c1,'--out2',c2,'--detect_adapter_for_pe','--trim_poly_g','--cut_front','--cut_tail','--thread','2','--html',p/'fastp.html','--json',p/'fastp.json'])
        run(['fastqc','--threads','1','--noextract','--outdir',p/'clean_qc',c1,c2])
        run(['spades.py','-1',c1,'-2',c2,'-o',p/'spades','-t','2','-m','4'], timeout=1200)
        assembly=p/'spades'/'contigs.fasta'
        assert assembly.is_file() and assembly.stat().st_size > 10000, 'Assembly too small for synthetic fixture'
        run(['quast.py',assembly,'-o',p/'quast','-t','2'])
        assert (p/'quast'/'report.tsv').is_file()
        run(['multiqc',p/'raw_qc',p/'clean_qc',p/'fastp.json',p/'quast','--outdir',p/'multiqc'])
        assert (p/'multiqc'/'multiqc_report.html').is_file()
        # Generic synthetic sequence: no positive gene findings expected.
        mlst_out = run(['mlst','--quiet',fasta])
        assert mlst_out.strip(), 'MLST produced no result row'
        for db in ['card','resfinder','vfdb','plasmidfinder']:
            out = run(['abricate','--quiet','--db',db,fasta])
            assert '#FILE' in out and '%IDENTITY' in out, f'ABRicate result header absent: {db}'
        run(['amrfinder','--nucleotide',fasta,'--threads','2','--output',p/'amr.tsv'])
        assert (p/'amr.tsv').is_file() and (p/'amr.tsv').stat().st_size > 0
        from openpyxl import Workbook, load_workbook
        w=Workbook(); w.active.append(['test','OK']); w.save(p/'report.xlsx')
        assert load_workbook(p/'report.xlsx').active['B1'].value=='OK'
    print('Offline synthetic smoke test OK', flush=True)

if __name__=='__main__':
    ap=argparse.ArgumentParser(); ap.add_argument('--check',action='store_true'); ap.add_argument('--smoke',action='store_true'); args=ap.parse_args()
    check()
    if args.smoke: smoke()
