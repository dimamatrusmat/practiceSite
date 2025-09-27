import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  StyleSheet,
  TextInput,
  TouchableOpacity,
  SafeAreaView,
  StatusBar,
  Alert,
  KeyboardAvoidingView,
  Platform,
  ScrollView,
} from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { router, useLocalSearchParams } from 'expo-router';

interface Note {
  id: string;
  title: string;
  content: string;
  created_at: string;
  updated_at: string;
}

const EXPO_PUBLIC_BACKEND_URL = process.env.EXPO_PUBLIC_BACKEND_URL;
const API_BASE = `${EXPO_PUBLIC_BACKEND_URL}/api`;

export default function NoteEditor() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const [note, setNote] = useState<Note | null>(null);
  const [title, setTitle] = useState('');
  const [content, setContent] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [isSaving, setIsSaving] = useState(false);
  const [hasChanges, setHasChanges] = useState(false);

  const isNewNote = id === 'new';

  useEffect(() => {
    if (!isNewNote) {
      loadNote();
    }
  }, [id]);

  useEffect(() => {
    if (note) {
      const titleChanged = title !== note.title;
      const contentChanged = content !== note.content;
      setHasChanges(titleChanged || contentChanged);
    } else if (isNewNote) {
      setHasChanges(title.trim() !== '' || content.trim() !== '');
    }
  }, [title, content, note]);

  const loadNote = async () => {
    try {
      setIsLoading(true);
      const response = await fetch(`${API_BASE}/notes/${id}`);
      if (response.ok) {
        const data = await response.json();
        setNote(data);
        setTitle(data.title);
        setContent(data.content);
      } else {
        Alert.alert('Ошибка', 'Заметка не найдена');
        router.back();
      }
    } catch (error) {
      console.error('Error loading note:', error);
      Alert.alert('Ошибка', 'Не удалось загрузить заметку');
      router.back();
    } finally {
      setIsLoading(false);
    }
  };

  const saveNote = async () => {
    if (!title.trim() && !content.trim()) {
      Alert.alert('Ошибка', 'Заполните заголовок или содержимое заметки');
      return;
    }

    try {
      setIsSaving(true);
      
      const noteData = {
        title: title.trim() || 'Без названия',
        content: content.trim(),
      };

      const url = isNewNote ? `${API_BASE}/notes` : `${API_BASE}/notes/${id}`;
      const method = isNewNote ? 'POST' : 'PUT';

      const response = await fetch(url, {
        method,
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(noteData),
      });

      if (response.ok) {
        const savedNote = await response.json();
        setNote(savedNote);
        setHasChanges(false);
        Alert.alert('Успешно', 'Заметка сохранена', [
          { text: 'OK', onPress: () => router.back() }
        ]);
      } else {
        Alert.alert('Ошибка', 'Не удалось сохранить заметку');
      }
    } catch (error) {
      console.error('Error saving note:', error);
      Alert.alert('Ошибка', 'Проблема с подключением');
    } finally {
      setIsSaving(false);
    }
  };

  const handleBack = () => {
    if (hasChanges) {
      Alert.alert(
        'Несохраненные изменения',
        'У вас есть несохраненные изменения. Что вы хотите сделать?',
        [
          { text: 'Отмена', style: 'cancel' },
          { text: 'Не сохранять', style: 'destructive', onPress: () => router.back() },
          { text: 'Сохранить', onPress: saveNote },
        ]
      );
    } else {
      router.back();
    }
  };

  const formatDate = (dateString: string) => {
    const date = new Date(dateString);
    return date.toLocaleString('ru-RU', {
      day: '2-digit',
      month: '2-digit',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    });
  };

  if (isLoading) {
    return (
      <SafeAreaView style={styles.container}>
        <StatusBar barStyle="light-content" backgroundColor="#000" />
        <View style={styles.centerContainer}>
          <Text style={styles.loadingText}>Загрузка...</Text>
        </View>
      </SafeAreaView>
    );
  }

  return (
    <SafeAreaView style={styles.container}>
      <StatusBar barStyle="light-content" backgroundColor="#000" />
      
      <KeyboardAvoidingView 
        behavior={Platform.OS === 'ios' ? 'padding' : 'height'}
        style={styles.keyboardAvoid}
      >
        {/* Header */}
        <View style={styles.header}>
          <TouchableOpacity onPress={handleBack} style={styles.backButton}>
            <Ionicons name="chevron-back" size={24} color="#007AFF" />
          </TouchableOpacity>
          
          <Text style={styles.headerTitle}>
            {isNewNote ? 'Новая заметка' : 'Редактирование'}
          </Text>
          
          <TouchableOpacity 
            onPress={saveNote} 
            style={[styles.saveButton, { opacity: isSaving ? 0.6 : 1 }]}
            disabled={isSaving}
          >
            <Text style={styles.saveButtonText}>
              {isSaving ? 'Сохранение...' : 'Готово'}
            </Text>
          </TouchableOpacity>
        </View>

        {/* Note Info */}
        {!isNewNote && note && (
          <View style={styles.noteInfo}>
            <Text style={styles.noteInfoText}>
              Создано: {formatDate(note.created_at)}
            </Text>
            {note.updated_at !== note.created_at && (
              <Text style={styles.noteInfoText}>
                Изменено: {formatDate(note.updated_at)}
              </Text>
            )}
          </View>
        )}

        {/* Editor */}
        <ScrollView style={styles.editorContainer} showsVerticalScrollIndicator={false}>
          <TextInput
            style={styles.titleInput}
            placeholder="Заголовок"
            placeholderTextColor="#8E8E93"
            value={title}
            onChangeText={setTitle}
            multiline
          />
          
          <TextInput
            style={styles.contentInput}
            placeholder="Начните писать..."
            placeholderTextColor="#8E8E93"
            value={content}
            onChangeText={setContent}
            multiline
            textAlignVertical="top"
          />
        </ScrollView>

        {/* Changes indicator */}
        {hasChanges && (
          <View style={styles.changesIndicator}>
            <Text style={styles.changesText}>Есть несохраненные изменения</Text>
          </View>
        )}
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#000',
  },
  keyboardAvoid: {
    flex: 1,
  },
  centerContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
  },
  loadingText: {
    color: '#8E8E93',
    fontSize: 16,
  },
  header: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingHorizontal: 16,
    paddingVertical: 12,
    borderBottomWidth: 1,
    borderBottomColor: '#1C1C1E',
  },
  backButton: {
    paddingVertical: 8,
    paddingRight: 8,
  },
  headerTitle: {
    fontSize: 18,
    fontWeight: '600',
    color: '#FFFFFF',
  },
  saveButton: {
    paddingVertical: 8,
    paddingLeft: 8,
  },
  saveButtonText: {
    fontSize: 16,
    color: '#007AFF',
    fontWeight: '600',
  },
  noteInfo: {
    paddingHorizontal: 16,
    paddingVertical: 8,
    borderBottomWidth: 1,
    borderBottomColor: '#1C1C1E',
  },
  noteInfoText: {
    fontSize: 12,
    color: '#8E8E93',
    marginBottom: 2,
  },
  editorContainer: {
    flex: 1,
    paddingHorizontal: 16,
  },
  titleInput: {
    fontSize: 24,
    fontWeight: 'bold',
    color: '#FFFFFF',
    paddingVertical: 16,
    paddingHorizontal: 0,
    textAlignVertical: 'top',
  },
  contentInput: {
    fontSize: 16,
    color: '#FFFFFF',
    lineHeight: 22,
    flex: 1,
    minHeight: 400,
    paddingHorizontal: 0,
    paddingTop: 0,
    paddingBottom: 32,
  },
  changesIndicator: {
    backgroundColor: '#FF9500',
    paddingHorizontal: 16,
    paddingVertical: 8,
  },
  changesText: {
    fontSize: 12,
    color: '#FFFFFF',
    textAlign: 'center',
    fontWeight: '500',
  },
});