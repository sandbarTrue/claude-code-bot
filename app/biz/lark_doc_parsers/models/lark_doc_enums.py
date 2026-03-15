from enum import Enum


class Language(Enum):
    PlainText = (1, "PlainText")
    ABAP = (2, "ABAP")
    Ada = (3, "Ada")
    Apache = (4, "Apache")
    Apex = (5, "Apex")
    Assembly_Language = (6, "Assembly Language")
    Bash = (7, "Bash")
    CSharp = (8, "C#")
    Cpp = (9, "C++")
    C = (10, "C")
    COBOL = (11, "COBOL")
    CSS = (12, "CSS")
    CoffeeScript = (13, "CoffeeScript")
    D = (14, "D")
    Dart = (15, "Dart")
    Delphi = (16, "Delphi")
    Django = (17, "Django")
    Dockerfile = (18, "Dockerfile")
    Erlang = (19, "Erlang")
    Fortran = (20, "Fortran")
    FoxPro = (21, "FoxPro")
    Go = (22, "Go")
    Groovy = (23, "Groovy")
    HTML = (24, "HTML")
    HTMLBars = (25, "HTMLBars")
    HTTP = (26, "HTTP")
    Haskell = (27, "Haskell")
    JSON = (28, "JSON")
    Java = (29, "Java")
    JavaScript = (30, "JavaScript")
    Julia = (31, "Julia")
    Kotlin = (32, "Kotlin")
    LaTeX = (33, "LaTeX")
    Lisp = (34, "Lisp")
    Logo = (35, "Logo")
    Lua = (36, "Lua")
    MATLAB = (37, "MATLAB")
    Makefile = (38, "Makefile")
    Markdown = (39, "Markdown")
    Nginx = (40, "Nginx")
    Objective_C = (41, "Objective-C")
    OpenEdgeABL = (42, "OpenEdge ABL")
    PHP = (43, "PHP")
    Perl = (44, "Perl")
    PostScript = (45, "PostScript")
    PowerShell = (46, "PowerShell")
    Prolog = (47, "Prolog")
    ProtoBuf = (48, "ProtoBuf")
    Python = (49, "Python")
    R = (50, "R")
    RPG = (51, "RPG")
    Ruby = (52, "Ruby")
    Rust = (53, "Rust")
    SAS = (54, "SAS")
    SCSS = (55, "SCSS")
    SQL = (56, "SQL")
    Scala = (57, "Scala")
    Scheme = (58, "Scheme")
    Scratch = (59, "Scratch")
    Shell = (60, "Shell")
    Swift = (61, "Swift")
    Thrift = (62, "Thrift")
    TypeScript = (63, "TypeScript")
    VBScript = (64, "VBScript")
    Visual_Basic = (65, "Visual Basic")
    XML = (66, "XML")
    YAML = (67, "YAML")
    CMake = (68, "CMake")
    Diff = (69, "Diff")
    Gherkin = (70, "Gherkin")
    GraphQL = (71, "GraphQL")
    OpenGL_Shading_Language = (72, "OpenGL Shading Language")
    Properties = (73, "Properties")
    Solidity = (74, "Solidity")
    TOML = (75, "TOML")

    def __init__(self, id: int, description: str):
        self.id = id
        self.description = description


class Alignment(Enum):
    Left = (1, "居左排版")
    Center = (2, "居中排版")
    Right = (3, "居右排版")

    def __init__(self, id: int, description: str):
        self.id = id
        self.description = description


from enum import Enum


class BlockTypeEnum(Enum):
    PAGE = (1, "页面 Block")
    TEXT = (2, "文本 Block")
    H1 = (3, "标题 1 Block")
    H2 = (4, "标题 2 Block")
    H3 = (5, "标题 3 Block")
    H4 = (6, "标题 4 Block")
    H5 = (7, "标题 5 Block")
    H6 = (8, "标题 6 Block")
    H7 = (9, "标题 7 Block")
    H8 = (10, "标题 8 Block")
    H9 = (11, "标题 9 Block")
    UNORDERED_LIST = (12, "无序列表 Block")
    ORDERED_LIST = (13, "有序列表 Block")
    CODE = (14, "代码块 Block")
    QUOTE = (15, "引用 Block")
    TODO = (17, "待办事项 Block")
    TABLE_VIEW = (18, "多维表格 Block")
    HIGHLIGHT = (19, "高亮块 Block")
    CONVERSATION_CARD = (20, "会话卡片 Block")
    FLOWCHART_UML = (21, "流程图 & UML Block")
    DIVIDER = (22, "分割线 Block")
    FILE = (23, "文件 Block")
    COLUMNS = (24, "分栏 Block")
    COLUMN = (25, "分栏列 Block")
    EMBED = (26, "内嵌网页 Block")
    IMAGE = (27, "图片 Block")
    OPEN_PLATFORM_WIDGET = (28, "开放平台小组件 Block")
    MINDNOTE = (29, "思维笔记 Block")
    SPREADSHEET = (30, "电子表格 Block")
    TABLE = (31, "表格 Block")
    TABLE_CELL = (32, "表格单元格 Block")
    VIEW = (33, "视图 Block")
    QUOTE_CONTAINER = (34, "引用容器 Block")
    TASK = (35, "任务 Block")
    OKR = (36, "OKR Block")
    OKR_OBJECTIVE = (37, "OKR Objective Block")
    OKR_KEY_RESULT = (38, "OKR Key Result Block")
    OKR_PROGRESS = (39, "OKR 进展 Block")
    DOC_WIDGET = (40, "文档小组件 Block")
    JIRA_ISSUE = (41, "Jira 问题 Block")
    WIKI_SUBDIR = (42, "Wiki 子目录 Block")
    WHITEBOARD = (43, "画板 Block")
    AGENDA = (44, "议程 Block")
    AGENDA_ITEM = (45, "议程项 Block")
    AGENDA_ITEM_TITLE = (46, "议程项标题 Block")
    AGENDA_ITEM_CONTENT = (47, "议程项内容 Block")
    LINK_PREVIEW = (48, "链接预览 Block")
    SOURCE_SYNC = (49, "源同步块，仅支持查询")
    QUOTE_SYNC = (50, "引用同步块，仅支持查询")
    WIKI_NEW_SUBDIR = (51, "Wiki 新版子目录")
    AI_TEMPLATE = (52, "AI 模板 Block，仅支持查询")
    TEMP = (53, "暂不支持")
    UNSUPPORTED = (999, "未支持 Block")

    def __init__(self, id: int, description: str):
        self.id = id
        self.description = description

    @classmethod
    def from_id(cls, id_: int) -> "BlockTypeEnum":
        for item in cls:
            if item.id == id_:
                return item
        raise ValueError(f"Unknown BlockTypeEnum id: {id_}")


class BackgroundColor(Enum):
    LIGHT_GRAY = ("LightGrayBackground", "浅灰色")
    LIGHT_RED = ("LightRedBackground", "浅红色")
    LIGHT_ORANGE = ("LightOrangeBackground", "浅橙色")
    LIGHT_YELLOW = ("LightYellowBackground", "浅黄色")
    LIGHT_GREEN = ("LightGreenBackground", "浅绿色")

    def __init__(self, code: str, description: str):
        self.code = code
        self.description = description


class IndentLevel(Enum):
    NO_INDENT = ("NoIndent", "无缩进")
    ONE_LEVEL_INDENT = ("OneLevelIndent", "一级缩进")

    def __init__(self, code: str, description: str):
        self.code = code
        self.description = description
