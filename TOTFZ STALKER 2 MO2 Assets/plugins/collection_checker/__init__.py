from .plugin import CollectionDiagnose, CollectionReportTool, RuleEditorTool

def createPlugins():
    return [CollectionDiagnose(), CollectionReportTool(), RuleEditorTool()]
