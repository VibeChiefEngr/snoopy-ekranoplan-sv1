"""Re-open an assembly STEP via XDE and count named parts / sub-assemblies."""
import sys
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.XCAFDoc import XCAFDoc_DocumentTool
from OCP.TDF import TDF_LabelSequence, TDF_Label
from OCP.TDataStd import TDataStd_Name
from OCP.IFSelect import IFSelect_RetDone
def name(l):
    a = TDataStd_Name()
    return a.Get_s() if False else (lambda at: at.Get().ToExtString() if l.FindAttribute(TDataStd_Name.GetID_s(), at) else '?')(TDataStd_Name())
fn = sys.argv[1]
doc = TDocStd_Document(TCollection_ExtendedString('d')); rd = STEPCAFControl_Reader(); rd.SetNameMode(True)
assert rd.ReadFile(fn) == IFSelect_RetDone; rd.Transfer(doc)
st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
free = TDF_LabelSequence(); st.GetFreeShapes(free)
cnt = {'asm': 0, 'part': 0}; names = []
def walk(l, depth):
    ref = TDF_Label()
    if st.IsReference_s(l): st.GetReferredShape_s(l, ref); l = ref
    n = name(l)
    if st.IsAssembly_s(l):
        cnt['asm'] += 1; names.append('  ' * depth + '[' + n + ']')
        comps = TDF_LabelSequence(); st.GetComponents_s(l, comps)
        for i in range(1, comps.Length() + 1): walk(comps.Value(i), depth + 1)
    else:
        cnt['part'] += 1; names.append('  ' * depth + n)
for i in range(1, free.Length() + 1): walk(free.Value(i), 0)
print('\n'.join(names)); print('ASSEMBLIES', cnt['asm'], 'PARTS', cnt['part'])
