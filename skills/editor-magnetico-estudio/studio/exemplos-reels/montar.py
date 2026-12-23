"""Monta as páginas dos exemplos de Reels (avatares) a partir do template r01: python3 montar.py"""
import json, pathlib
AQUI = pathlib.Path(__file__).parent; AV = pathlib.Path.home() / 'Constancy-Videos/avatares'
tpl = (AQUI.parent / 'templates/r01-formatos-reels.html').read_text()
def P(p): return 'file://' + str(AV / p)
H = json.load(open(AV / 'homem/palavras.json')); M = json.load(open(AV / 'mulher/palavras.json'))
EX = {
 'react-dividida': dict(formato='react-dividida', dur=17.2, video=P('homem/video.webm'), pessoa=P('homem/pessoa.webm'), ref=P('ref/casa.png'), refTipo='imagem',
   refRotulo='IMÓVEL EM ORLANDO', palavras=H, legY=820,
   letras=[dict(ini=1.3, fim=2.4, texto='ORLANDO', camada='atras', y=40, tam=200, cor='#090B0A'), dict(ini=6.6, fim=8.5, texto='$2.800', camada='atras', y=30, tam=220, cor='#090B0A'),
           dict(ini=14.6, fim=16.0, texto='PATRIMÔNIO', camada='atras', y=60, tam=128, cor='#090B0A'), dict(ini=16.2, fim=17.2, texto='me chama no *direct*', camada='frente', y=560, tam=64)],
   camera=[[0,1,0,0],[4.6,1,0,0],[5.2,1.1,0,-30],[8.9,1.1,0,-30],[9.5,1,0,0],[14.4,1,0,0],[15,1.12,0,-40],[17.2,1.12,0,-40]]),
 'comparativo': dict(formato='comparativo', dur=17.2, video=P('homem/video.webm'), pessoa=P('homem/pessoa.webm'), palavras=H, legY=1300,
   letras=[dict(ini=.1, fim=2.3, texto='pare de *pagar*', camada='frente', y=290, tam=64), dict(ini=.4, fim=2.3, texto='ALUGUEL', camada='atras', y=450, tam=196, cor='#090B0A'),
           dict(ini=14.6, fim=16.0, texto='PATRIMÔNIO', camada='atras', y=480, tam=128, cor='#090B0A'), dict(ini=16.2, fim=17.2, texto='me chama no *direct*', camada='frente', y=1180, tam=72)],
   camera=[[0,1.06,0,-20],[2.4,1.06,0,-20],[3,1.25,0,190],[13.4,1.25,0,190],[14,1.12,0,-30],[16,1.12,0,-30],[16.6,1,0,0],[17.2,1,0,0]],
   comp=dict(a=dict(h='ALUGUEL', v='$2.800', itens=[['Dinheiro que não volta',7.7],['Reajuste todo ano',8.1]]),
             b=dict(h='COMPRA', v='≈ $2.900', itens=[['Entrada planejada',10.3],['Parcela fixa',12.0]]), ini=2.5, revelaA=4.1, revelaB=8.94, ate=14.0)),
 'react-janela': dict(formato='react-janela', dur=17.76, video=P('mulher/video.webm'), pessoa=P('mulher/pessoa.webm'), ref=P('ref/exemplo-motion.webm'), refTipo='video',
   refRotulo='EXEMPLO', palavras=M, legY=905,
   letras=[dict(ini=14.28, fim=17.76, texto='comenta *GANCHO*', camada='frente', y=760, tam=72)],
   camera=[[0,1,0,0],[12,1,0,0],[12.6,1.06,0,-20],[17.76,1.06,0,-20]]),
 'dor-solucao': dict(formato='dor-solucao', dur=17.76, video=P('mulher/video.webm'), pessoa=P('mulher/pessoa.webm'), palavras=M, legY=1240,
   letras=[dict(ini=2.7, fim=4.6, texto='3s', camada='atras', y=380, tam=260), dict(ini=14.28, fim=17.76, texto='comenta *GANCHO*', camada='frente', y=330, tam=110)],
   camera=[[0,1.08,0,40],[4.5,1.08,0,40],[5.2,1.2,0,150],[11.4,1.2,0,150],[12,1.1,0,0],[14,1.1,0,0],[14.4,1,0,0],[17.76,1,0,0]],
   ds=dict(chip='SEU VÍDEO MORRE EM', dor='Sem gancho, a pessoa *passa direto*', sol='Com gancho, ela *para, assiste e salva*', iniDor=5.5, iniSol=7.72, ate=11.5, anel=[.3,4.4])),
 'letreiro-realtor': dict(formato='cheio', dur=17.2, video=P('homem/video.webm'), pessoa=P('homem/pessoa.webm'), palavras=H, legY=1330,
   letras=[dict(ini=.1, fim=1.3, texto='pare de *pagar*', camada='frente', y=230, tam=70), dict(ini=.45, fim=2.3, texto='ALUGUEL', camada='atras', y=440, tam=200, cor='#090B0A'),
           dict(ini=4.1, fim=5.95, texto='3 QUARTOS', camada='atras', y=450, tam=170, cor='#090B0A'), dict(ini=6.55, fim=8.8, texto='$2.800', camada='atras', y=430, tam=240, cor='#090B0A'),
           dict(ini=8.94, fim=11.7, texto='a *parcela*', camada='frente', y=300, tam=76), dict(ini=11.8, fim=13.4, texto='PERTO', camada='atras', y=440, tam=220, cor='#090B0A'),
           dict(ini=13.5, fim=14.5, texto='a *diferença?*', camada='frente', y=300, tam=76), dict(ini=14.6, fim=16.1, texto='PATRIMÔNIO', camada='atras', y=470, tam=140, cor='#090B0A'),
           dict(ini=16.2, fim=17.2, texto='me chama no *direct*', camada='frente', y=1180, tam=72)],
   camera=[[0,1.12,0,-40],[2.3,1.12,0,-40],[3,1,0,0],[4,1,0,0],[4.6,1.06,0,-20],[6.3,1.06,0,-20],[6.9,1,0,0],[8.8,1,0,0],[9.4,1.04,0,0],[11.6,1.04,0,0],[12.1,1.14,0,-50],[13.4,1.14,0,-50],[14,1,0,0],[14.5,1,0,0],[15.1,1.1,0,-30],[17.2,1.1,0,-30]]),
 'livre-motion': dict(formato='cheio', dur=17.76, video=P('mulher/video.webm'), pessoa=P('mulher/pessoa.webm'), palavras=M, legY=1240,
   letras=[dict(ini=2.6, fim=4.6, texto='3 SEGUNDOS', camada='atras', y=380, tam=140), dict(ini=14.28, fim=17.76, texto='comenta *GANCHO*', camada='frente', y=330, tam=100)],
   ins=[dict(ini=5.45, fim=7.6, src=P('ref/e11.webm'), modo='cheia', de=.6), dict(ini=8.85, fim=11.4, src=P('ref/e21.webm'), modo='card', de=.4), dict(ini=12.05, fim=14.1, src=P('ref/e07.webm'), modo='cheia', de=.8)],
   camera=[[0,1.06,0,30],[2.5,1.06,0,30],[3.1,1.14,0,-10],[4.7,1.14,0,-10],[5.3,1,0,0],[8.6,1,0,0],[9.2,1,0,0],[11.4,1,0,0],[12,1,0,0],[14.2,1,0,0],[14.8,1.08,0,40],[17.76,1.08,0,40]]),
 'numeros-vidro': dict(formato='cheio', dur=17.2, video=P('homem/video.webm'), pessoa=P('homem/pessoa.webm'), palavras=H, legY=1330,
   letras=[dict(ini=.1, fim=2.3, texto='pare de *pagar aluguel*', camada='frente', y=330, tam=70), dict(ini=14.6, fim=16.1, texto='PATRIMÔNIO', camada='atras', y=470, tam=140, cor='#090B0A'),
           dict(ini=16.2, fim=17.2, texto='me chama no *direct*', camada='frente', y=1180, tam=72)],
   num=[dict(ini=4.1, fim=8.8, rot='ALUGUEL · 3 QUARTOS', valor=2800, pre='$', suf=' /mês', x=220, y=200, barras=[30,45,55,70,90]),
        dict(ini=8.94, fim=13.4, rot='PARCELA DA MESMA CASA', valor=2900, pre='≈ $', suf=' /mês', x=220, y=200, barras=[90,88,90,89,90])],
   camera=[[0,1.1,0,-30],[2.3,1.1,0,-30],[2.9,1,0,0],[3.8,1,0,0],[4.4,1,0,0],[13.4,1,0,0],[14,1.08,0,-20],[17.2,1.08,0,-20]]),
 'corte-seco': dict(formato='cheio', dur=17.76, video=P('mulher/video.webm'), pessoa=P('mulher/pessoa.webm'), palavras=M, legY=1240, letras=[],
   camera=[[0,1,0,0],[5.3,1,0,0],[5.5,1.1,0,-20],[7.6,1.1,0,-20],[7.75,1,0,0],[12,1,0,0],[12.15,1.08,0,-10],[14.1,1.08,0,-10],[14.3,1.14,0,-30],[17.76,1.14,0,-30]]),
}
for nome, c in EX.items():
    html = tpl.replace('<script src="../motor/temas3d.js"></script>', f'<script>window.CONTEUDO={json.dumps(c, ensure_ascii=False)};</script>\n<script src="../motor/temas3d.js"></script>')
    (AQUI / f'{nome}.html').write_text(html); print('ok', nome)
