# Widens the output of a trained model for a dictionary that has characters added at its end,
# so that training goes on from what the model knows instead of from the stock weights.
#   widen.py <dictionary before> <dictionary after> <weights before, without .pdparams> <weights after>
# (train.sh widen runs it in the training image.)
# A model of PP-OCRv6 writes one of: nothing, each character of the dictionary in its order, a
# space. The space comes last, so characters added to the dictionary's end go in before it. The
# head that guides training has four signs before the characters, and after them the space and
# one more; it is widened the same way. What the model has for every character before stays
# where it was, row for row.
# The new characters begin as the average of the emoji the model already knows, since emoji is
# what is added, and a little less likely than any of them: until training has shown the model
# a new character it reads as it did before.
import sys
import numpy as np, paddle
before = [l.rstrip('\n') for l in open(sys.argv[1], encoding='utf-8')]
after = [l.rstrip('\n') for l in open(sys.argv[2], encoding='utf-8')]
assert after[:len(before)] == before, 'the dictionary after must be the one before with characters added at its end'
added = len(after) - len(before); assert added > 0 and len(set(after)) == len(after), 'nothing added, or a character twice'
emoji = np.array([i for i, c in enumerate(before) if len(c) == 1 and (ord(c) >= 0x1F000 or 0x2600 <= ord(c) <= 0x27BF)])
assert len(emoji), 'the dictionary before has no emoji to begin the new characters from'
LESS = 4.0   # how much less likely than the average emoji a new character begins
state = paddle.load(sys.argv[3] + '.pdparams'); widened = 0
for name, value in state.items():
    a = value.numpy() if hasattr(value, 'numpy') else np.asarray(value)
    for axis, size in enumerate(a.shape):
        # (signs before the characters, signs after them): the head that writes has "nothing"
        # before and the space after; the head that guides has four before, and after them the
        # space and one it does not use
        ends = {len(before) + 2: (1, 1), len(before) + 6: (4, 2)}.get(size)
        if ends is None: continue
        lead, tail = ends
        a = np.moveaxis(a, axis, 0); like = a[lead + emoji].mean(axis=0, keepdims=True)
        if a.ndim == 1: like = like - LESS   # a bias
        new = np.concatenate([a[:-tail], np.repeat(like, added, axis=0), a[-tail:]], axis=0).astype(a.dtype)
        a = np.moveaxis(new, 0, axis); widened += 1
        print(f'{name}: {size} -> {a.shape[axis]}')
        break
    state[name] = paddle.to_tensor(a) if hasattr(value, 'numpy') else a
assert widened >= 2, 'the parts of the model that have the size of the dictionary before were not found'
paddle.save(state, sys.argv[4] + '.pdparams')
print(f'characters {len(before)} -> {len(after)}, parts widened {widened}')
