# Interactive Terminal Mode — Future Design Only

当前 Beta 的编辑器试运行仍对 Command 步骤采用隐藏终端模式：后台运行 `cmd.exe` 或 PowerShell，等待完成，并在 LaunchFlow 内置日志中记录 stdout、stderr 和 return code。

Professional 导出的独立启动器与试运行不再使用同一套控制台语义：命令步骤会使用 `CREATE_NEW_CONSOLE` 弹出可交互的控制台窗口，并继承标准输入输出，便于查看输出和交互。这不是下文所述的完整“交互式终端”功能，也不使用 `start cmd`、`powershell -NoExit` 或新的步骤类型。Basic 导出启动器不包含 Command 步骤。本轮没有实现内置的完整交互式终端。

未来若设计“显示终端/交互式终端”，必须先明确：

- 流程是否等待终端窗口关闭，以及何时进入下一步骤；
- 是否允许键盘输入、Ctrl+C 和交互式程序；
- 显示窗口后是否仍能可靠捕获 stdout/stderr；
- 用户关闭窗口、命令退出和 LaunchFlow 退出之间的生命周期；
- 试运行与导出 EXE 如何保持相同语义；
- 安全提示、日志留存、编码和 Windows Terminal/CMD/PowerShell 的选择边界。

在这些问题形成独立设计和测试合同前，不得把当前导出启动器弹出的控制台表述为已交付的完整交互式终端，也不得把编辑器试运行的隐藏控制台语义与该未来设计混为一谈。编辑器试运行应继续使用隐藏控制台，并将输出记录到日志。
