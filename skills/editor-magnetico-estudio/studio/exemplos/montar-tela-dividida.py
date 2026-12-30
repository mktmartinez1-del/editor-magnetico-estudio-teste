"""EXEMPLO · tela dividida (r02) com marca salva, rosto seguido e um motion por frase.
Copie para <projeto>/studio/montar.py e troque PROJETO, MARCA, as CENAS (uma por frase, com os tempos da fala) e os respiros.
Antes: preparar.py (transcrição em assets/transcript.json e assets/fala.json), o vídeo da fala em assets/video/fala.webm
e a trilha do rosto (enquadrar.py assets/video/fala.mp4 assets/video/fala.rosto.json).
Depois: mixar.py (cliques) e o render em pedaços com render_partes.py."""
import json, os, pathlib, sys
H = pathlib.Path.home()
PROJETO = H / 'Constancy-Videos/projetos/AAAA-MM-DD_nome-do-video'   # troque
MARCA = 'exemplo'                                                     # id em ~/Constancy-Videos/marcas (ou o exemplo do pacote)
AQUI = pathlib.Path(__file__).resolve()
# a skill: a pasta de onde este exemplo veio, ou ESTUDIO_SKILL, ou a instalada em ~/.claude/skills
SK = pathlib.Path(os.environ['ESTUDIO_SKILL']) if os.environ.get('ESTUDIO_SKILL') else (AQUI.parents[2] if (AQUI.parents[1] / 'templates').is_dir() else H / '.claude/skills/editor-magnetico-estudio')
sys.path.insert(0, str(SK / 'studio/motor')); import marca as MP
T = SK / 'studio/templates'
P = PROJETO
W = [[w['start'], w['end'], w['text']] for w in json.load(open(P / 'assets/transcript.json'))['words']]
DUR = round(json.load(open(P / 'assets/fala.json'))['duracao'], 3)
M = MP.carregar(MARCA) or json.load(open(SK / f'studio/marcas-exemplo/{MARCA}/marca.json', encoding='utf-8'))
R = P / 'assets/video/fala.rosto.json'
ROSTO = json.load(open(R))['trilha'] if R.exists() else None

# uma cena por frase: ini = 0,2 s antes da palavra-gatilho; h1/h2 = o título (h2 em destaque); o resto são os campos do tipo
CENAS = [
    dict(ini=0, tipo='saldo', h1='Em 30 dias', h2='o resultado', rotulo='Resultado do mês', de=0, ate=12000, prefixo='R$ ', chip='exemplo', tNum=1.2),
    dict(ini=5.0, tipo='lista', h1='O passo a passo', h2='em 3 etapas', titulo='Você faz assim',
         itens=[dict(tx='Primeiro passo', tag='feito', t=5.6), dict(tx='Segundo passo', tag='feito', t=6.4), dict(tx='Terceiro passo', tag='feito', t=7.2)]),
    dict(ini=10.0, tipo='proposta', h1='Me chama', h2='no direct', de=M.get('arroba') or '@seuperfil', msg='Quero saber mais!',
         sim='Depois', nao='Responder', clique=1.5, ok='RESPONDIDO'),
]
CHEIA = [[8.0, 10.0]]            # respiros com o rosto em tela cheia
DEST = ['resultado', 'passo', 'direct']   # palavras em destaque na legenda
C = dict(dur=DUR, video='file://' + str(P / 'assets/video/fala.webm'), base='file://' + str(P) + '/', palavras=W, cenas=CENAS, cheia=CHEIA,
         cores=MP.cores_r02(M), destaques=DEST, fonte='uma', legenda='seca')
if ROSTO:
    C['rosto'] = ROSTO
tpl = (T / 'r02-tela-dividida.html').read_text()
pag = tpl.replace('<script>\n// Tela dividida', f'<script>window.CONTEUDO={json.dumps(C, ensure_ascii=False)};</script>\n<script>\n// Tela dividida', 1)
assert pag != tpl
(P / 'studio').mkdir(exist_ok=True)
(T / f'_{P.name}.html').write_text(pag)
json.dump(dict(nome=P.name, template='r02-tela-dividida', musica='nenhuma', marca=MARCA,
               conteudo={**C, 'video': 'assets/video/fala.webm', 'videoPrevia': 'assets/video/fala.mp4', 'base': ''}),
          open(P / 'studio/edicao.json', 'w'), ensure_ascii=False, indent=1)
cues = [{'t': c['ini'], 'som': 'clique', 'vol': .18} for c in CENAS[1:]] + [{'t': a, 'som': 'clique', 'vol': .15} for a, b in CHEIA]
(P / 'audio').mkdir(exist_ok=True)
json.dump(sorted(cues, key=lambda c: c['t']), open(P / 'audio/cues.json', 'w'))
print('ok', len(CENAS), 'cenas · página', T / f'_{P.name}.html')
