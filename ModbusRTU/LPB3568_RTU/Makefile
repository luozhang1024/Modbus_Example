ARCH?=x86
#定义变量
TARGET = QMB3568_main
#存放中间文件的路径
BUILD_DIR=build
SRC_DIR=src
INC_DIR=include
#源文件
SRC=$(wildcard $(SRC_DIR)/*.c)
#目标文件
OBJS=$(patsubst %.c,$(BUILD_DIR)/%.o,$(notdir $(SRC)))
#头文件
DEPS= $(wildcard $(INC_DIR)/*.h)
#指定头文件路径
CFLAGS=$(patsubst %,-I%,$(INC_DIR))
$(info $(ARCH))
ifeq ($(ARCH),x86)
CC=gcc
else
CC=aarch64-linux-gnu-gcc
endif
#目标文件
$(BUILD_DIR)/$(TARGET): $(OBJS)
	$(CC) -o $@ $^  $(CFLAGS)
$(BUILD_DIR)/%.o: $(SRC_DIR)/%.c 
	@mkdir -p $(BUILD_DIR)
	$(CC) -c -o  $@ $< $(CFLAGS)
.PHONY: clean cleanall
clean:
	rm -rf $(BUILD_DIR)
cleanall:
	rm -rf build_*
