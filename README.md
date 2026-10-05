# maciso

`maciso` 是一个用于从官方 macOS 安装程序创建可启动 ISO 镜像的命令行工具。

工具调用 Apple 官方提供的 `createinstallmedia` 构建安装介质，再使用 `hdiutil` 完成镜像转换，可用于虚拟机和测试环境。

直接使用完整的 macOS 安装器 App，无需第三方系统镜像。

## 一、工作原理

```text
Install macOS *.app
        ↓
创建 sparseimage
        ↓
createinstallmedia 写入安装文件
        ↓
整理并转换镜像
        ├── ISO
        └── DMG（可选生成）
```

### ISO 镜像文件

ISO 为主要产物，可供 VMware、VirtualBox、UTM、QEMU/KVM 等虚拟化环境使用。实际启动兼容性取决于 macOS 版本、处理器架构和虚拟机配置。

### DMG 镜像文件

DMG 为 macOS 原生磁盘镜像格式，适合在 Finder 中挂载、分发，以及备份和归档。

## 二、运行环境

- macOS。
- Python 3.9 或更高版本，无需第三方 Python 依赖。
- 完整的 macOS 安装器 App，包含可在当前系统运行的 `createinstallmedia`。
- 管理员权限。

工具依赖 `createinstallmedia` 和 `hdiutil`，必须在 macOS 上运行，无法直接在 Windows 或 Linux 中生成安装镜像。

## 三、获取 macOS 安装程序

请先将完整的 macOS 安装器 App 安装到 `/Applications`，例如：

```text
/Applications/Install macOS Sequoia.app
/Applications/Install macOS Sonoma.app
```

可参考以下下载资源：

### gibMacOS（推荐）

[gibMacOS](https://github.com/corpnewt/gibMacOS)

### IPSW 下载站

[IPSW.me](https://ipsw.me)

准备好完整的安装器 App 即可使用本工具。若下载的是安装器 `.pkg` 包，先运行该安装包，将安装器 App 安装到机器上。

## 四、使用方法

### 1. 运行脚本

在项目目录中，使用管理员权限执行：

```bash
sudo python3 maciso.py
```

程序自动检测 `/Applications` 中的 macOS 安装器，根据提示选择一个安装器即可开始制作。

默认生成 ISO；如需同时生成压缩 DMG：

```bash
sudo python3 maciso.py --export-dmg
```

### 2. 等待镜像生成

工具自动完成以下步骤：

1. 创建并挂载 sparseimage 镜像。
2. 写入 macOS 安装文件。
3. 卸载并整理镜像，转换为 ISO。
4. 根据参数生成压缩 DMG。
5. 删除中间 sparseimage 文件。

整个过程可能持续数分钟或更久，具体取决于安装程序大小、存储设备性能和系统负载。

### 3. 输出文件

镜像生成在运行命令时的当前工作目录。在项目目录运行时，示例输出为：

```text
├── maciso.py
├── Install macOS Sequoia.iso
└── Install macOS Sequoia.dmg
```

**制作前会删除当前目录内选中安装器的同名 `.sparseimage`、`.cdr`、`.iso` 和 `.dmg` 文件，以释放磁盘空间。** 需要保留旧文件时，请提前移走或重命名。

## 五、压缩 ISO（可选）

ISO 本身不采用 DMG 的压缩格式。如果需要用于网络传输或分发，可使用 7-Zip、ZIP 或 TAR.XZ 等格式打包。

压缩后的体积取决于 macOS 版本及镜像内容。

## 六、注意事项

### 1. 预留足够磁盘空间

制作过程中会同时占用安装器、中间 sparseimage 和 ISO 的空间；启用 DMG 导出时，还需要额外空间。

以 macOS Sequoia 为例：

| 文件 | 参考大小（十进制 GB） |
| --- | --- |
| 安装程序 | 约 15.68 GB |
| sparseimage 容量 | 约 18.04 GB |
| ISO | 约 18.04 GB |
| DMG | 约 16.56 GB |

以上仅供参考，实际大小以安装器和生成文件为准。脚本会检查可用空间，制作前仍应留有余量。

### 2. 系统数据占用异常

频繁挂载、卸载和转换大型镜像后，可能出现“系统数据”占用增长或删除后空间未立即释放的情况。

可先检查镜像是否仍处于挂载状态，必要时重新启动系统后再检查。

### 3. 写入安装文件失败，错误详情为空

老旧安装器在当前系统上运行时，可能出现如下输出：

```text
[ERROR] 安装文件写入失败
[ERROR] 错误详情：
```

请检查安装器完整性、签名及其与当前系统的兼容性，必要时重新获取安装器。空白错误详情本身无法确定失败原因。

### 4. 生成的 ISO 无法启动

镜像生成成功后，仍需在目标环境中验证启动。请检查 macOS 版本、处理器架构及虚拟机配置是否匹配，并确认使用的是完整 macOS 安装器 App。

## 七、免责声明

本工具仅调用 Apple 官方提供的系统工具完成镜像制作，不包含任何 macOS 系统文件。

用户需自行获取合法的 macOS 安装程序，并遵守 Apple 软件许可协议。

作者不提供任何 macOS 安装镜像或授权服务。
