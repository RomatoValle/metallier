from calculs import calcul_entraxes, calcul_escalier, repartition_trous, trous_peripherie

def test_entraxes_vides_egaux():
    r = calcul_entraxes(2000, 20, 110)
    assert r.nb_barreaux == 15
    assert abs(r.vide - 106.25) < 1e-6 and r.vide <= 110
    assert abs(r.positions[-1] + 10 + r.vide - 2000) < 1e-6

def test_entraxes_nombre_impose():
    r = calcul_entraxes(2000, 20, 110, 12)
    assert r.nb_barreaux == 12 and r.depasse
    assert abs(r.vide - (2000 - 240) / 13) < 1e-6
    assert not calcul_entraxes(2000, 20, 110, 16).depasse

def test_escalier_blondel():
    opts = calcul_escalier(2700)
    assert opts and all(600 <= 2 * o.hauteur + o.giron <= 640 for o in opts)
    reco = [o for o in opts if o.recommande][0]
    assert reco.nb_hauteurs == 15 and abs(reco.giron - 270) < 1e-6

def test_percages():
    r = repartition_trous(1000, 50, 14, entraxe_approx=200)
    assert r.nb_trous == 6 and abs(r.entraxe - 180) < 1e-6 and r.positions[-1] == 950
    r = repartition_trous(500, 40, 14, nb_trous=3)
    assert r.positions == [40, 250, 460] and not r.alertes
    assert repartition_trous(500, 5, 14, nb_trous=2).alertes
    assert len(trous_peripherie([1, 2, 3, 4], [1, 2, 3])) == 10
    assert len(trous_peripherie([1, 2, 3, 4], [1, 2])) == 8
    assert len(trous_peripherie([1, 2, 3], [5])) == 3

if __name__ == "__main__":
    test_entraxes_vides_egaux(); test_entraxes_nombre_impose(); test_escalier_blondel(); test_percages(); print("OK")
