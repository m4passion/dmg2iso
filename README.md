# maciso

`maciso` 是一个用于从官方 macOS 安装程序创建可启动 macOS ISO 镜像的命令行工具

该工具调用苹果官方提供的 `createinstallmedia` 工具构建安装介质  
并最终生成可用于虚拟机、测试环境或其他用途的启动 ISO 镜像

支持 macOS 10.13 High Sierra 至最新版本的官方安装程序

无需第三方镜像文件，直接使用 Apple 官方安装程序生成可启动 ISO

---

# 一、工作原理

`maciso` 使用苹果官方安装程序中的 `createinstallmedia` 工具创建启动介质，并自动完成镜像转换流程：

```text
Install macOS *.app
        ↓
 createinstallmedia
        ↓
   Sparse Image
        ↓
       DMG
        ↓
       ISO
```

生成的 ISO 镜像可用于：

* VMware
* VirtualBox
* UTM
* Parallels Desktop
* QEMU/KVM
* 其他支持 ISO 启动的虚拟化环境

---

# 二、运行环境

## 系统要求

* macOS
* Python 3.8 或更高版本

由于工具依赖苹果官方提供的：

* `createinstallmedia`
* `hdiutil`

因此必须在 macOS 环境下运行，无法直接在 Windows 或 Linux 环境中生成 macOS 安装镜像

---

# 三、获取 macOS 安装程序

请先将官方 macOS 安装程序下载并安装至：

```text
/Applications
```

例如：

```text
/Applications/Install macOS Sequoia.app
/Applications/Install macOS Sonoma.app
```

可通过以下方式获取安装程序：

### gibMacOS（推荐）

https://github.com/corpnewt/gibMacOS

### IPSW 下载站

https://ipsw.me

---

# 四、使用方法

## 1. 运行脚本

使用管理员权限执行：

```bash
sudo python3 maciso.py
```

程序会自动检测系统中的 macOS 安装程序并提示选择

---

## 2. 等待镜像生成

工具将自动完成以下步骤：

1. 创建临时 Sparse Image
2. 写入 macOS 安装介质
3. 转换为压缩 DMG
4. 生成可启动 ISO

整个过程可能持续数分钟，具体取决于：

* 安装程序大小
* 存储设备性能
* CPU 性能

---

## 3. 输出文件

生成完成后，文件位于：

```text
mac-installer-iso/
```

示例：

```text
mac-installer-iso/
├── Install macOS Sequoia.dmg
└── Install macOS Sequoia.iso
```

说明：

* DMG 文件适用于 macOS 环境
* ISO 文件适用于支持 EFI 启动的虚拟机环境，或用于制作可启动安装介质

---

# 五、压缩 ISO（可选）

由于 ISO 文件本身不具备 DMG 的压缩能力，因此其体积通常大于对应的 DMG 文件

如果需要用于网络传输或分发，建议使用：

* 7-Zip（推荐）
* ZIP
* TAR.XZ

等压缩格式进行打包

压缩后的体积取决于 macOS 版本及镜像内容，通常可减少数百 MB 至数 GB

---

# 六、注意事项

## 1. 预留足够磁盘空间

镜像生成过程中会同时存在：

* 安装程序
* 临时 Sparse Image
* DMG 文件
* ISO 文件

以 macOS Sequoia 为例：

| 文件           | 参考大小（macOS 10进制标准） |
| -------------- |--------------------|
| 安装程序       | 约 15.66 GB         |
| Sparse Image   | 约 18.04 GB         |
| DMG            | 约 16.56 GB         |
| ISO            | 约 18.04 GB         |

建议至少预留 50GB～70GB 可用空间

---

## 2. 系统数据占用异常

频繁挂载、卸载和转换大型镜像后，macOS 可能出现“系统数据”占用异常增长的情况

这可能是镜像卸载失败的原因，通常重新启动系统即可恢复正常

## 3. 写入安装器文件到镜像文件失败时出现空白错误

当操作老旧的镜像文件提示可能提示如下错误：

```text
[ERROR] 写入安装器文件到镜像文件失败
[ERROR] 错误命令: /Applications/Install macOS High Sierra Beta.app/Contents/Resources/createinstallmedia --volume /Volumes/sparseImage --nointeraction
[ERROR] 错误原因: 
```

可能原因

* macOS 安装器签名已过期，导致 createinstallmedia 无法写入镜像文件
* 使用的安装器版本过旧，不再被当前系统支持

解决方法

* 使用较新的 macOS 安装器
* 尝试调整系统时间后重新执行

## 4. 制作的 ISO 镜像文件无法启动

部分 Apple Silicon 的 Restore IPSW 虽然可转换为 ISO，但生成的镜像可能无法启动

这是因为 Restore IPSW 主要用于设备恢复，并非用于制作标准启动安装盘

相比通过 gibMacOS 获取的 macOS Installer，其基于官方安装器体系，可用于制作可启动介质

---

# 七、免责声明

本工具仅调用苹果官方提供的系统工具完成镜像制作，不包含任何 macOS 系统文件

用户需自行获取合法的 macOS 安装程序，并遵守 Apple 软件许可协议

作者不提供任何 macOS 安装镜像、下载链接或授权服务
