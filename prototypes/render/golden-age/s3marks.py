"""Scene-local motion-mark helpers in galib.mark's comment format (so galib.split_layers cuts them out), for scenes
whose marks open and close in different branches of the code (slot 3)."""


def mopen(s, name, group):
    s._mk = name
    s.add(f'<!--mark:{name}:{group}--><g id="m-{name}" data-motion="{group}">')


def mclose(s):
    s.add(f'</g><!--/mark:{s._mk}-->')
