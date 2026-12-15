import cadquery as cq
_C = dict(gray=(.55, .55, .58), black=(.12, .12, .12), orange=(.95, .55, .1), lightgray=(.8, .8, .82),
          steelblue=(.27, .51, .71), gold=(.95, .78, .2), firebrick=(.7, .13, .13), dimgray=(.35, .35, .37),
          seagreen=(.18, .55, .34))


def COL(name):
    return cq.Color(*_C[name])
