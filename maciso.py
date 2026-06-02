#!/usr/bin/env python3
import argparse
import glob
import os
import pwd
import re
import shutil
import signal
import subprocess
import sys
from time import sleep

ColorRed = "\033[0;31m"
ColorYellow = "\033[0;33m"
ColorGreen = "\033[0;32m"
ColorReset = "\033[0m"


def PRINT(msg: str):
    print(msg)


def INFO(msg: str):
    print(f"[INFO] {msg}")


def SUCCESS(msg: str):
    print(f"{ColorGreen}[SUCCESS] {msg}{ColorReset}")


def WARN(msg: str):
    print(f"{ColorYellow}[WARN] {msg}{ColorReset}")


def ERROR(msg: str):
    print(f"{ColorRed}[ERROR] {msg}{ColorReset}", file=sys.stderr)


installer = None
sparse_image = None
cdr_image = None
iso_image = None
generate_dmg = False
dmg_image = None
sparse_image_size: int = 0


def check_root_privilege():
    if os.geteuid() != 0:
        ERROR("必须使用 sudo 权限运行此工具。示例: sudo ./maciso")
        sys.exit(1)


def list_installers():
    pattern = os.path.join("/Applications", "Install macOS *.app")
    installer_list = glob.glob(pattern)
    if not installer_list:
        ERROR("未在 /Applications 目录下找到 macOS 安装器")
        sys.exit(1)
    return installer_list


def choose_installer(installer_list):
    PRINT("检测到以下 macOS 安装器：")
    for i, path in enumerate(installer_list, 1):
        print(f"[{i}] {os.path.basename(path).replace('.app', '')}")
    while True:
        try:
            choice = int(input("请选择要制作镜像的 macOS 安装器序号:"))
            if 1 <= choice <= len(installer_list):
                INFO("选择的安装器是：" + installer_list[choice - 1])
                return installer_list[choice - 1]
            WARN("输入无效，请输入有效的数字")
        except ValueError:
            WARN("输入无效，请输入有效的数字")


def detach_volume():
    cleanup_volumes("")


def detach_volume_with_installer(installer):
    cleanup_volumes(installer)


def cleanup_volumes(installer):
    volumes = []
    if os.path.exists("/Volumes/sparseImage"):
        volumes.append("/Volumes/sparseImage")
    if os.path.exists("/Volumes/Shared Support"):
        volumes.append("/Volumes/Shared Support")

    if installer == "":
        try:
            for f in os.listdir("/Volumes"):
                full_path = os.path.join("/Volumes", f)
                if os.path.isdir(full_path) and f.startswith("Install macOS"):
                    volumes.append(full_path)
        except OSError:
            pass
    else:
        base_name = os.path.basename(installer)
        volume_name = base_name.removesuffix(".app")
        volumes.append(os.path.join("/Volumes", volume_name))

    if len(volumes) > 0:
        INFO("开始清理挂载卷...")
        sleep(3)
        for volume in set(volumes):
            run_command(["hdiutil", "detach", "-force", volume], "清理挂载卷时发生错误，请尝试手动清理或重启系统")
        INFO("挂载卷清理完成")


def delete_junk_image():
    for p in [sparse_image, dmg_image, iso_image]:
        try:
            if p and os.path.exists(p):
                os.remove(p)
        except Exception:
            pass


def run_command(cmd, msg):
    try:
        subprocess.run(
            cmd,
            check=True,
            stdout=sys.stdout,
            stderr=subprocess.PIPE,
            text=True
        )
    except subprocess.CalledProcessError as e:
        ERROR(f"{msg}")
        ERROR(f"错误命令: {' '.join(e.cmd)}")
        ERROR(f"错误原因: {e.stderr.strip()}")
        sleep(3)
        detach_volume()
        delete_junk_image()
        sys.exit(1)


def check_disk_space(installer_size, sparse_image_size):
    try:
        disk = shutil.disk_usage(os.getcwd())
        free_gb = disk.free / 1_000_000_000
        if generate_dmg:
            required_gb = (installer_size * 2 + sparse_image_size) / 1_000_000_000
        else:
            required_gb = (installer_size + sparse_image_size) / 1_000_000_000
        if disk.free < installer_size + sparse_image_size:
            ERROR(f"磁盘空间不足！")
            ERROR(f"需要预留空间：{required_gb:.2f} GB")
            ERROR(f"当前剩余空间：{free_gb:.2f} GB")
            sys.exit(1)
    except Exception:
        ERROR("无法检查磁盘空间剩余空间")
        sys.exit(1)


def create_sparseimage(installer_name, sparse_image):
    result = subprocess.run(
        ["du", "-sk", installer_name],
        capture_output=True,
        text=True,
        check=True
    )

    installer_size = int(result.stdout.split()[0]) * 1024
    global sparse_image_size
    sparse_image_size = int(installer_size * 1.15)
    # 检查剩余空间
    check_disk_space(installer_size, sparse_image_size)
    INFO(
        f"安装器大小为 {installer_size / 1_000_000_000:.2f} GB，预创建 sparseimage 镜像文件大小为 {sparse_image_size / 1_000_000_000:.2f} GB")
    INFO("开始创建 sparseimage 镜像文件...")
    run_command([
        "hdiutil", "create",
        "-type", "SPARSE",
        "-size", str(int(sparse_image_size / 1024 / 1024)) + "m",
        "-layout", "SPUD",
        "-fs", "HFS+J",
        "-volname", "sparseimage",
        "-o", sparse_image
    ], "创建 sparseimage 镜像文件失败")
    INFO("创建 sparseimage 镜像文件成功")


def get_new_sparse_image_size(error_msg):
    match = re.search(r"An additional\s+([\d.]+)\s*(KB|MB|GB)", error_msg)
    if match:
        value = float(match.group(1))
        unit = match.group(2)
        if unit == "KB":
            needed = int(value * 1000)
        elif unit == "MB":
            needed = int(value * 1000 * 1000)
        elif unit == "GB":
            needed = int(value * 1000 * 1000 * 1000)
        else:
            needed = 0
    else:
        needed = 0
    if needed == 0:
        ERROR("解析额外容量需求时失败，退出")
        detach_volume()
        delete_junk_image()
        sys.exit(1)
    new_sparse_image_size = sparse_image_size + needed
    return new_sparse_image_size


def create_install_media_to_sparseimage(installer, sparse_image):
    try:
        INFO("开始挂载 sparseimage 镜像文件...")
        run_command(["hdiutil", "attach", sparse_image, "-mountpoint", "/Volumes/sparseimage", "-nobrowse"],
                    "挂载 sparseimage 镜像文件失败")
        INFO("挂载 sparseimage 镜像文件成功")
        createinstallmedia = os.path.join(installer, "Contents/Resources/createinstallmedia")
        if not os.path.exists(createinstallmedia):
            ERROR(f"无法找到 createinstallmedia 工具，工具路径：{createinstallmedia}")
            sys.exit(1)
        PRINT("========================================")
        PRINT("开始写入安装文件（耗时较长，请耐心等待）")
        PRINT("========================================")
        subprocess.run(
            [createinstallmedia, "--volume", "/Volumes/sparseimage", "--nointeraction"],
            check=True,
            stdout=sys.stdout,
            stderr=subprocess.PIPE,
            text=True
        )
        INFO("成功写入安装文件到 sparseimage 镜像文件")
        detach_volume_with_installer(installer)
    except subprocess.CalledProcessError as e:
        WARN("sparseimage 镜像文件初始容量不足，开始尝试调整容量")
        WARN(f"错误提示: {e.stderr.strip()}")
        detach_volume()
        error_msg = e.stderr.strip()
        if "/Volumes/sparseimage is not large enough for install media" in error_msg:
            new_sparse_image_size = get_new_sparse_image_size(error_msg)
            run_command(
                ["hdiutil", "resize", "-size", f"{new_sparse_image_size / 1024 / 1024 + 10}m", f"{sparse_image}"],
                "扩容 sparseimage 镜像文件失败")
            INFO(
                f"sparseimage 镜像文件扩容完成，最新容量为 {new_sparse_image_size / 1_000_000_000:.2f} GB，重新尝试写入")
            create_install_media_to_sparseimage(installer, sparse_image)
        else:
            ERROR("写入安装文件到 sparseimage 镜像文件失败")
            ERROR(f"错误命令: {' '.join(e.cmd)}")
            ERROR(f"错误原因: {e.stderr.strip()}")
            sleep(3)
            detach_volume()
            delete_junk_image()
            sys.exit(1)


def convert_sparseimage_to_iso(sparse_image, cdr_image, iso_image):
    INFO("正在转换 sparseimage 镜像文件并压缩为 ISO 镜像文件...")
    run_command(["hdiutil", "compact", sparse_image], "压缩 sparseimage 镜像文件时发生错误")
    run_command(["hdiutil", "resize", "-sectors", "min", sparse_image], "压缩 sparseimage 镜像文件时发生错误")
    run_command(["hdiutil", "convert", sparse_image, "-format", "UDTO", "-o", cdr_image],
                "转换 sparseimage 镜像文件为 CDR 时发生错误")
    os.rename(cdr_image, iso_image)
    SUCCESS("成功转换 sparseimage 镜像文件并压缩为 ISO 镜像文件")


def convert_sparseimage_to_dmg(sparse_image, dmg_image):
    INFO("正在转换 sparseimage 镜像文件并压缩为 DMG 镜像文件...")
    run_command(["hdiutil", "convert", sparse_image, "-format", "UDZO", "-o", dmg_image], "转换镜像文件为dmg时发生错误")
    SUCCESS("成功转换 sparseimage 镜像文件并压缩为 DMG 镜像文件")


def handle_interrupt(signum, frame):
    raise KeyboardInterrupt


signal.signal(signal.SIGINT, handle_interrupt)
parser = argparse.ArgumentParser(description="macOS 可启动 ISO 镜像镜像制作工具")
parser.add_argument("--export-dmg", action="store_true", help="生成 DMG 镜像文件")
if __name__ == "__main__":
    args = parser.parse_args()
    PRINT("========================================")
    PRINT("   macOS 可启动 ISO 镜像镜像制作工具      ")
    PRINT("========================================")
    check_root_privilege()
    # 获取所有的安装器文件
    installer_list = list_installers()
    # 选择要进行转换的安装器
    installer = choose_installer(installer_list)
    installer_name = os.path.basename(installer).replace(".app", "")
    # 定义工作目录
    output_dir = os.getcwd()
    # 定义文件信息
    sparse_image = os.path.join(output_dir, installer_name + ".sparseimage")
    cdr_image = os.path.join(output_dir, installer_name + ".cdr")
    iso_image = os.path.join(output_dir, installer_name + ".iso")
    # 检查是否生成 dmg 镜像文件
    if args.export_dmg:
        generate_dmg = True
        dmg_image = os.path.join(output_dir, installer_name + ".dmg")

    try:
        # 卸载所有已经挂载的镜像文件
        detach_volume()
        # 清理残余镜像文件
        delete_junk_image()
        # 创建 sparseimage 镜像文件
        create_sparseimage(installer, sparse_image)
        # 把安装器写入到 sparseimage 镜像中
        create_install_media_to_sparseimage(installer, sparse_image)
        # 生成镜像文件
        # 转换 sparseimage 为 ISO
        convert_sparseimage_to_iso(sparse_image, cdr_image, iso_image)
        if generate_dmg:
            # 转换 sparseimage 并压缩为 DMG
            convert_sparseimage_to_dmg(sparse_image, dmg_image)
        os.remove(sparse_image)
        # 修改文件权限便于修改文件
        sudo_user = os.environ.get("SUDO_USER")
        if sudo_user:
            uid = pwd.getpwnam(sudo_user).pw_uid
            gid = pwd.getpwnam(sudo_user).pw_gid
            os.chown(iso_image, uid, gid)
            os.chmod(iso_image, 0o644)
            PRINT("========================================")
            SUCCESS("macOS 可启动 ISO 镜像制作完成")
            SUCCESS(f"文件路径为：{iso_image}")
            PRINT("========================================")
            if dmg_image and os.path.exists(dmg_image):
                os.chown(dmg_image, uid, gid)
                os.chmod(dmg_image, 0o644)
                SUCCESS("DMG 镜像制作完成")
                SUCCESS(f"文件路径为：{dmg_image}")
                PRINT("========================================")
    except KeyboardInterrupt:
        WARN("检测到用户主动停止运行 (Ctrl+C)，正在清理本次转换中生成的所有文件...")
        detach_volume()
        delete_junk_image()
        INFO("文件已清理，退出")
        sys.exit(1)
    except Exception as e:
        ERROR(f"发生未知错误: {e}")
        INFO("正在清理本次转换中生成的所有文件...")
        detach_volume()
        delete_junk_image()
        INFO("文件已清理，退出")
        sys.exit(1)
