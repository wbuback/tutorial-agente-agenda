from agenda import Agenda, ULTIMA_HORA
import unittest
class Fluxo(unittest.TestCase):
    def setUp(self):
        self.a=Agenda(':memory:')
        self.addCleanup(self.a.db.close)
    def test_consulta(self):
        self.assertEqual(self.a.pedir('O que eu tenho às 15h?')['msg'],'15h · Consulta')
        self.assertEqual(self.a.pedir('Estou livre às 16h?')['msg'],'16h · Livre')
    def test_proposta(self):
        r=self.a.pedir('Marca uma reunião às 15h')
        self.assertEqual(r['hora'],16)
        self.assertNotIn(16,self.a.listar())
        self.a.confirmar(r['chave'])
        self.assertEqual(self.a.listar()[16],'Reunião')
        self.assertIn(b'T160000',self.a.exportar(16))
        self.assertIn('encerrada',self.a.confirmar(r['chave'])['msg'])
    def test_disputa(self):
        p,q=[self.a.pedir('Agendar reunião às 16h') for _ in range(2)]
        self.a.confirmar(q['chave'])
        self.assertIn('ocupado',self.a.confirmar(p['chave'])['msg'])
        self.assertEqual(self.a.pedir('Agendar reunião às 15h')['hora'],18)
    def test_limites(self):
        for texto in ('Não marque uma reunião às 16h','Marca às 14:30','Marque reunião às 24h'):
            self.assertNotIn('chave',self.a.pedir(texto))
        for hora in range(18,ULTIMA_HORA+1):
            self.a.confirmar(self.a.pedir(f'Agendar reunião às {hora}h')['chave'])
        self.assertNotIn('chave',self.a.pedir('Agendar reunião às 17h'))
if __name__=='__main__':unittest.main()
